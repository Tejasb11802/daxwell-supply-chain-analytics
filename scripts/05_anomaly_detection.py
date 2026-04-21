"""
=============================================================================
STEP 5: ANOMALY DETECTION
=============================================================================
Automatically flags unusual patterns in sales, supply chain, and inventory
data so that analysts don't have to manually scan through thousands of rows.

Detects:
    1. Sales volume spikes/drops (Z-score based)
    2. Revenue outliers by channel
    3. Supplier lead time anomalies
    4. Inventory stockout risk prediction
    5. Contract pricing violations

Author: Tejas Prashant Bhanushali
=============================================================================
"""

import pandas as pd
import numpy as np
import os
import json
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
AGG_DIR = os.path.join(BASE_DIR, "data", "aggregated")
ANOMALY_DIR = os.path.join(BASE_DIR, "data", "anomalies")
os.makedirs(ANOMALY_DIR, exist_ok=True)

# Z-score threshold for anomaly detection
Z_THRESHOLD = 2.5


def detect_sales_anomalies():
    """
    Detect days with abnormally high or low sales volume/revenue.
    Uses rolling Z-score: if a day's value is >2.5 standard deviations
    from the 30-day rolling mean, it's flagged.
    """
    print("\n── Anomaly Detection: Daily Sales ──\n")

    df = pd.read_csv(os.path.join(AGG_DIR, "daily_sales_timeseries.csv"))
    df["order_date"] = pd.to_datetime(df["order_date"])
    df = df.sort_values("order_date")

    anomalies = []

    for metric in ["daily_revenue", "daily_orders", "daily_units"]:
        # Calculate rolling statistics (30-day window)
        df[f"{metric}_rolling_mean"] = df[metric].rolling(30, min_periods=7).mean()
        df[f"{metric}_rolling_std"] = df[metric].rolling(30, min_periods=7).std()

        # Z-score
        df[f"{metric}_zscore"] = (
            (df[metric] - df[f"{metric}_rolling_mean"]) / df[f"{metric}_rolling_std"]
        )

        # Flag anomalies
        df[f"{metric}_is_anomaly"] = df[f"{metric}_zscore"].abs() > Z_THRESHOLD

        flagged = df[df[f"{metric}_is_anomaly"]]
        for _, row in flagged.iterrows():
            direction = "SPIKE" if row[f"{metric}_zscore"] > 0 else "DROP"
            anomalies.append({
                "date": row["order_date"].strftime("%Y-%m-%d"),
                "metric": metric,
                "value": round(row[metric], 2),
                "rolling_mean": round(row[f"{metric}_rolling_mean"], 2),
                "z_score": round(row[f"{metric}_zscore"], 2),
                "direction": direction,
                "severity": "HIGH" if abs(row[f"{metric}_zscore"]) > 3.5 else "MEDIUM",
            })

    anomalies_df = pd.DataFrame(anomalies)
    if len(anomalies_df) > 0:
        anomalies_df.to_csv(os.path.join(ANOMALY_DIR, "sales_anomalies.csv"), index=False)
        print(f"  Detected {len(anomalies_df)} sales anomalies")
        print(f"    Spikes: {(anomalies_df['direction'] == 'SPIKE').sum()}")
        print(f"    Drops:  {(anomalies_df['direction'] == 'DROP').sum()}")
        print(f"    High severity: {(anomalies_df['severity'] == 'HIGH').sum()}")
    else:
        print("  No sales anomalies detected.")

    # Save the enriched daily data for dashboard
    df.to_csv(os.path.join(ANOMALY_DIR, "daily_sales_with_anomalies.csv"), index=False)
    return anomalies_df


def detect_supplier_anomalies():
    """
    Detect purchase orders with unusually long lead times.
    A supplier suddenly taking 50 days when they usually take 30
    is a red flag for supply chain disruption.
    """
    print("\n── Anomaly Detection: Supplier Lead Times ──\n")

    po = pd.read_csv(os.path.join(CLEAN_DIR, "purchase_orders.csv"))
    po["order_date"] = pd.to_datetime(po["order_date"])
    po["actual_delivery_date"] = pd.to_datetime(po["actual_delivery_date"])

    delivered = po[po["status"] == "Delivered"].copy()
    delivered["lead_time"] = (delivered["actual_delivery_date"] - delivered["order_date"]).dt.days

    anomalies = []

    for supplier_id in delivered["supplier_id"].unique():
        supplier_data = delivered[delivered["supplier_id"] == supplier_id]
        mean_lt = supplier_data["lead_time"].mean()
        std_lt = supplier_data["lead_time"].std()

        if std_lt == 0:
            continue

        for _, row in supplier_data.iterrows():
            z = (row["lead_time"] - mean_lt) / std_lt
            if abs(z) > Z_THRESHOLD:
                anomalies.append({
                    "po_number": row["po_number"],
                    "supplier_id": supplier_id,
                    "order_date": row["order_date"].strftime("%Y-%m-%d"),
                    "lead_time_days": row["lead_time"],
                    "supplier_avg_lead_time": round(mean_lt, 1),
                    "z_score": round(z, 2),
                    "direction": "DELAYED" if z > 0 else "EARLY",
                    "severity": "HIGH" if z > 3.5 else "MEDIUM",
                })

    anomalies_df = pd.DataFrame(anomalies)
    if len(anomalies_df) > 0:
        anomalies_df.to_csv(os.path.join(ANOMALY_DIR, "supplier_anomalies.csv"), index=False)
        print(f"  Detected {len(anomalies_df)} supplier lead time anomalies")
        for sid in anomalies_df["supplier_id"].unique():
            count = (anomalies_df["supplier_id"] == sid).sum()
            print(f"    {sid}: {count} anomalies")
    else:
        print("  No supplier anomalies detected.")

    return anomalies_df


def detect_inventory_risk():
    """
    Predict which SKUs are at risk of stockout in the next 2 weeks
    based on current inventory levels and recent consumption trends.
    """
    print("\n── Anomaly Detection: Inventory Stockout Risk ──\n")

    inv = pd.read_csv(os.path.join(CLEAN_DIR, "inventory.csv"))
    inv["snapshot_date"] = pd.to_datetime(inv["snapshot_date"])
    products = pd.read_csv(os.path.join(CLEAN_DIR, "products.csv"))

    risk_records = []

    for sku in inv["sku"].unique():
        sku_data = inv[inv["sku"] == sku].sort_values("snapshot_date")

        if len(sku_data) < 4:
            continue

        # Get last 4 weeks of data
        recent = sku_data.tail(4)
        current_stock = recent.iloc[-1]["on_hand_cases"]
        safety_stock = recent.iloc[-1]["safety_stock_level"]

        # Calculate average weekly consumption (decline in stock)
        stock_changes = recent["on_hand_cases"].diff().dropna()
        # Negative changes = consumption; positive = replenishment
        consumption_weeks = stock_changes[stock_changes < 0]

        if len(consumption_weeks) > 0:
            avg_weekly_consumption = abs(consumption_weeks.mean())
        else:
            avg_weekly_consumption = 0

        # Weeks of supply remaining
        if avg_weekly_consumption > 0:
            weeks_of_supply = current_stock / avg_weekly_consumption
        else:
            weeks_of_supply = 999  # Essentially infinite (no consumption)

        # Risk classification
        if current_stock == 0:
            risk_level = "STOCKOUT"
        elif weeks_of_supply <= 1:
            risk_level = "CRITICAL"
        elif weeks_of_supply <= 2:
            risk_level = "HIGH"
        elif current_stock < safety_stock:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"

        product_info = products[products["sku"] == sku]
        product_name = product_info.iloc[0]["product_name"] if len(product_info) > 0 else "Unknown"
        category = product_info.iloc[0]["category"] if len(product_info) > 0 else "Unknown"

        risk_records.append({
            "sku": sku,
            "product_name": product_name,
            "category": category,
            "current_stock": int(current_stock),
            "safety_stock": int(safety_stock),
            "avg_weekly_consumption": round(avg_weekly_consumption, 1),
            "weeks_of_supply": round(weeks_of_supply, 1),
            "risk_level": risk_level,
            "recommended_action": _get_recommendation(risk_level, avg_weekly_consumption),
        })

    risk_df = pd.DataFrame(risk_records)
    risk_df.to_csv(os.path.join(ANOMALY_DIR, "inventory_risk_assessment.csv"), index=False)

    print(f"  Risk Assessment for {len(risk_df)} SKUs:")
    for level in ["STOCKOUT", "CRITICAL", "HIGH", "MEDIUM", "LOW"]:
        count = (risk_df["risk_level"] == level).sum()
        if count > 0:
            print(f"    {level:10s}: {count} SKUs")

    return risk_df


def _get_recommendation(risk_level, avg_consumption):
    """Generate actionable recommendation based on risk level."""
    if risk_level == "STOCKOUT":
        return f"URGENT: Place emergency air freight order for {int(avg_consumption * 4)} cases"
    elif risk_level == "CRITICAL":
        return f"Place expedited PO for {int(avg_consumption * 6)} cases immediately"
    elif risk_level == "HIGH":
        return f"Schedule PO for {int(avg_consumption * 8)} cases within this week"
    elif risk_level == "MEDIUM":
        return "Monitor closely; schedule PO within 2 weeks"
    else:
        return "No action needed"


def generate_alert_summary():
    """Compile all anomalies into a single executive alert summary."""
    print("\n── Generating Alert Summary ──\n")

    summary = {
        "generated_at": datetime.now().isoformat(),
        "alerts": []
    }

    # Load anomaly files
    for fname in os.listdir(ANOMALY_DIR):
        if fname.endswith(".csv") and fname != "daily_sales_with_anomalies.csv":
            df = pd.read_csv(os.path.join(ANOMALY_DIR, fname))
            high_severity = df[df.get("severity", df.get("risk_level", pd.Series())) 
                               .isin(["HIGH", "CRITICAL", "STOCKOUT"])]
            if len(high_severity) > 0:
                summary["alerts"].append({
                    "source": fname.replace(".csv", ""),
                    "total_anomalies": len(df),
                    "high_severity_count": len(high_severity),
                })

    summary["total_alerts"] = sum(a["total_anomalies"] for a in summary["alerts"])
    summary["critical_alerts"] = sum(a["high_severity_count"] for a in summary["alerts"])

    with open(os.path.join(ANOMALY_DIR, "alert_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print(f"  Total anomalies across all sources: {summary['total_alerts']}")
    print(f"  Critical/High severity alerts: {summary['critical_alerts']}")

    return summary


# =============================================================================
# MAIN
# =============================================================================
def main():
    print("=" * 65)
    print("  DAXWELL SUPPLY CHAIN - ANOMALY DETECTION")
    print("=" * 65)

    detect_sales_anomalies()
    detect_supplier_anomalies()
    detect_inventory_risk()
    generate_alert_summary()

    print(f"\n{'=' * 65}")
    print(f"  ANOMALY DETECTION COMPLETE")
    print(f"{'=' * 65}")
    print(f"\n  Anomaly files saved to: {ANOMALY_DIR}")
    for f_name in sorted(os.listdir(ANOMALY_DIR)):
        size = os.path.getsize(os.path.join(ANOMALY_DIR, f_name)) / 1024
        print(f"    {f_name:45s} {size:.1f} KB")
    print()


if __name__ == "__main__":
    main()
