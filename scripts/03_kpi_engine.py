"""
=============================================================================
STEP 3: KPI ENGINE
=============================================================================
Computes core business KPIs across three domains that Daxwell cares about:
    1. Supply Chain KPIs  (supplier reliability, lead times, fill rates)
    2. Financial KPIs     (revenue, margins, channel profitability)
    3. Operations KPIs    (inventory turnover, stockout rate, order velocity)

Uses SQL-style queries via pandasql (or plain pandas) to demonstrate
SQL proficiency alongside Python.

Author: Tejas Prashant Bhanushali
=============================================================================
"""

import pandas as pd
import numpy as np
import os
import json
from datetime import datetime

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
AGG_DIR = os.path.join(BASE_DIR, "data", "aggregated")
KPI_DIR = os.path.join(BASE_DIR, "data", "kpis")
os.makedirs(KPI_DIR, exist_ok=True)


def load_clean_data():
    """Load all Silver-layer tables."""
    data = {}
    for table in ["products", "suppliers", "customers", "purchase_orders",
                   "sales_orders", "contracts", "inventory"]:
        path = os.path.join(CLEAN_DIR, f"{table}.csv")
        data[table] = pd.read_csv(path, parse_dates=True)
    return data


# =============================================================================
# SUPPLY CHAIN KPIs
# =============================================================================
def compute_supply_chain_kpis(data):
    """KPIs that measure how well the supply chain is performing."""
    print("\n── Supply Chain KPIs ──\n")
    po = data["purchase_orders"]
    suppliers = data["suppliers"]
    kpis = {}

    # Parse dates
    po["order_date"] = pd.to_datetime(po["order_date"])
    po["actual_delivery_date"] = pd.to_datetime(po["actual_delivery_date"])
    po["expected_delivery_date"] = pd.to_datetime(po["expected_delivery_date"])

    delivered = po[po["status"] == "Delivered"].copy()

    # KPI 1: Overall On-Time Delivery Rate
    on_time = (delivered["actual_delivery_date"] <= delivered["expected_delivery_date"]).mean()
    kpis["on_time_delivery_rate"] = round(on_time * 100, 2)
    print(f"  On-Time Delivery Rate:      {kpis['on_time_delivery_rate']}%")

    # KPI 2: Average Lead Time (days)
    delivered["lead_time"] = (delivered["actual_delivery_date"] - delivered["order_date"]).dt.days
    kpis["avg_lead_time_days"] = round(delivered["lead_time"].mean(), 1)
    print(f"  Avg Lead Time:              {kpis['avg_lead_time_days']} days")

    # KPI 3: Lead Time Variability (std dev)
    kpis["lead_time_std_days"] = round(delivered["lead_time"].std(), 1)
    print(f"  Lead Time Variability:      {kpis['lead_time_std_days']} days (std)")

    # KPI 4: PO Cancellation Rate
    total_pos = len(po)
    cancelled = (po["status"] == "Cancelled").sum()
    kpis["po_cancellation_rate"] = round(cancelled / total_pos * 100, 2)
    print(f"  PO Cancellation Rate:       {kpis['po_cancellation_rate']}%")

    # KPI 5: Quality Hold Rate
    quality_holds = (po["status"] == "Quality Hold").sum()
    kpis["quality_hold_rate"] = round(quality_holds / total_pos * 100, 2)
    print(f"  Quality Hold Rate:          {kpis['quality_hold_rate']}%")

    # KPI 6: Supplier On-Time Ranking
    supplier_otd = (
        delivered.groupby("supplier_id")
        .apply(lambda x: pd.Series({
            "total_deliveries": len(x),
            "on_time_pct": round(
                (x["actual_delivery_date"] <= x["expected_delivery_date"]).mean() * 100, 2
            ),
            "avg_lead_time": round(x["lead_time"].mean(), 1),
        }))
        .reset_index()
    )
    supplier_otd = supplier_otd.merge(
        suppliers[["supplier_id", "supplier_name"]], on="supplier_id", how="left"
    )
    supplier_otd = supplier_otd.sort_values("on_time_pct", ascending=False)
    supplier_otd.to_csv(os.path.join(KPI_DIR, "supplier_scorecard.csv"), index=False)
    print(f"\n  Supplier Scorecard:")
    for _, row in supplier_otd.iterrows():
        print(f"    {row['supplier_name'][:35]:35s} OTD: {row['on_time_pct']}%  "
              f"Avg Lead: {row['avg_lead_time']} days")

    # KPI 7: Spend by Shipping Method
    spend_by_method = (
        po.groupby("shipping_method")["total_cost_usd"]
        .agg(["sum", "count"])
        .round(2)
        .reset_index()
    )
    spend_by_method.columns = ["shipping_method", "total_spend", "po_count"]
    kpis["ocean_freight_pct"] = round(
        spend_by_method[spend_by_method["shipping_method"] == "Ocean Freight"]["total_spend"].sum()
        / spend_by_method["total_spend"].sum() * 100, 2
    )
    print(f"\n  Ocean Freight Spend Share:   {kpis['ocean_freight_pct']}%")

    return kpis


# =============================================================================
# FINANCIAL KPIs
# =============================================================================
def compute_financial_kpis(data):
    """KPIs that measure revenue, profitability, and channel performance."""
    print("\n── Financial KPIs ──\n")
    sales = data["sales_orders"]
    sales["order_date"] = pd.to_datetime(sales["order_date"])
    kpis = {}

    # KPI 1: Total Revenue
    kpis["total_revenue"] = round(sales["total_revenue_usd"].sum(), 2)
    print(f"  Total Revenue:              ${kpis['total_revenue']:,.2f}")

    # KPI 2: Total Gross Profit
    kpis["total_gross_profit"] = round(sales["gross_profit_usd"].sum(), 2)
    print(f"  Total Gross Profit:         ${kpis['total_gross_profit']:,.2f}")

    # KPI 3: Overall Gross Margin
    kpis["overall_gross_margin_pct"] = round(
        kpis["total_gross_profit"] / kpis["total_revenue"] * 100, 2
    )
    print(f"  Overall Gross Margin:       {kpis['overall_gross_margin_pct']}%")

    # KPI 4: Revenue by Channel
    channel_rev = sales.groupby("channel")["total_revenue_usd"].sum().round(2)
    for ch in ["Amazon", "Institutional", "DTC"]:
        key = f"revenue_{ch.lower()}"
        kpis[key] = channel_rev.get(ch, 0)
        pct = round(kpis[key] / kpis["total_revenue"] * 100, 1)
        print(f"  Revenue ({ch:15s}):  ${kpis[key]:>12,.2f}  ({pct}%)")

    # KPI 5: Average Order Value by Channel
    aov = sales.groupby("channel")["total_revenue_usd"].mean().round(2)
    print(f"\n  Avg Order Value:")
    for ch, val in aov.items():
        kpis[f"aov_{ch.lower()}"] = val
        print(f"    {ch:15s}: ${val:,.2f}")

    # KPI 6: Month-over-Month Revenue Growth (latest vs prior)
    monthly = sales.set_index("order_date").resample("ME")["total_revenue_usd"].sum()
    if len(monthly) >= 2:
        latest = monthly.iloc[-1]
        prior = monthly.iloc[-2]
        kpis["mom_revenue_growth_pct"] = round((latest - prior) / prior * 100, 2)
        print(f"\n  MoM Revenue Growth:         {kpis['mom_revenue_growth_pct']}%")

    # KPI 7: Revenue by Product Category
    products = data["products"]
    cat_map = products.set_index("sku")["category"].to_dict()
    sales["category"] = sales["sku"].map(cat_map)
    cat_rev = sales.groupby("category")["total_revenue_usd"].sum().sort_values(ascending=False)
    print(f"\n  Revenue by Category:")
    for cat, rev in cat_rev.items():
        pct = round(rev / kpis["total_revenue"] * 100, 1)
        print(f"    {cat:20s}: ${rev:>12,.2f}  ({pct}%)")

    # KPI 8: Payment Status Distribution
    payment = sales.groupby("payment_status")["total_revenue_usd"].sum()
    overdue = payment.get("Overdue", 0)
    kpis["overdue_revenue"] = round(overdue, 2)
    kpis["overdue_pct"] = round(overdue / kpis["total_revenue"] * 100, 2)
    print(f"\n  Overdue Revenue:            ${kpis['overdue_revenue']:,.2f} ({kpis['overdue_pct']}%)")

    return kpis


# =============================================================================
# OPERATIONS KPIs
# =============================================================================
def compute_operations_kpis(data):
    """KPIs that measure warehouse and operational efficiency."""
    print("\n── Operations KPIs ──\n")
    inventory = data["inventory"]
    sales = data["sales_orders"]
    inventory["snapshot_date"] = pd.to_datetime(inventory["snapshot_date"])
    sales["order_date"] = pd.to_datetime(sales["order_date"])
    kpis = {}

    # KPI 1: Current Stockout Rate (latest snapshot)
    latest = inventory[inventory["snapshot_date"] == inventory["snapshot_date"].max()]
    kpis["current_stockout_rate"] = round(latest["is_stockout"].mean() * 100, 2)
    print(f"  Current Stockout Rate:      {kpis['current_stockout_rate']}%")

    # KPI 2: Below Safety Stock Rate
    kpis["below_safety_stock_rate"] = round(latest["is_below_safety_stock"].mean() * 100, 2)
    print(f"  Below Safety Stock Rate:    {kpis['below_safety_stock_rate']}%")

    # KPI 3: Average Days of Supply
    kpis["avg_days_of_supply"] = round(
        latest["on_hand_cases"].sum() / (sales["quantity_cases"].sum() / len(sales["order_date"].unique())),
        1
    )
    print(f"  Avg Days of Supply:         {kpis['avg_days_of_supply']} days")

    # KPI 4: Inventory Turnover (annualized)
    total_cogs = sales["total_cost_usd"].sum() if "total_cost_usd" in sales.columns else 0
    avg_inventory_value = latest["on_hand_cases"].mean() * 10  # rough estimate
    if avg_inventory_value > 0:
        years_of_data = len(sales["order_date"].unique()) / 365
        annual_cogs = total_cogs / years_of_data
        kpis["inventory_turnover"] = round(annual_cogs / avg_inventory_value, 2)
    else:
        kpis["inventory_turnover"] = 0
    print(f"  Inventory Turnover:         {kpis['inventory_turnover']}x")

    # KPI 5: Order Fulfillment Velocity (orders per day)
    total_days = (sales["order_date"].max() - sales["order_date"].min()).days
    kpis["orders_per_day"] = round(len(sales) / total_days, 1)
    print(f"  Orders Per Day:             {kpis['orders_per_day']}")

    # KPI 6: Historical Stockout Frequency
    kpis["historical_stockout_pct"] = round(inventory["is_stockout"].mean() * 100, 2)
    print(f"  Historical Stockout Rate:   {kpis['historical_stockout_pct']}%")

    # KPI 7: Inventory Health Distribution
    if "inventory_health" in inventory.columns:
        health_dist = inventory.groupby("inventory_health").size()
        total = health_dist.sum()
        print(f"\n  Inventory Health Distribution:")
        for status, count in health_dist.items():
            pct = round(count / total * 100, 1)
            print(f"    {str(status):12s}: {count:>6,} snapshots ({pct}%)")

    return kpis


# =============================================================================
# CONTRACT COMPLIANCE
# =============================================================================
def compute_contract_compliance(data):
    """Check if actual sales prices match contracted rates."""
    print("\n── Contract Compliance ──\n")
    contracts = data["contracts"]
    sales = data["sales_orders"]
    kpis = {}

    contracts["contract_start"] = pd.to_datetime(contracts["contract_start"])
    contracts["contract_end"] = pd.to_datetime(contracts["contract_end"])
    sales["order_date"] = pd.to_datetime(sales["order_date"])

    # Get institutional sales only
    inst_sales = sales[sales["channel"] == "Institutional"].copy()

    # Merge sales with contracts on customer_id + sku
    merged = inst_sales.merge(
        contracts[["customer_id", "sku", "contracted_price_usd", "contract_start", "contract_end"]],
        on=["customer_id", "sku"],
        how="inner"
    )

    # Filter to sales within contract period
    in_period = merged[
        (merged["order_date"] >= merged["contract_start"]) &
        (merged["order_date"] <= merged["contract_end"])
    ].copy()

    if len(in_period) > 0:
        # Check if actual price is within 5% of contracted price
        in_period["price_variance_pct"] = round(
            (in_period["unit_price_usd"] - in_period["contracted_price_usd"])
            / in_period["contracted_price_usd"] * 100, 2
        )
        in_period["is_compliant"] = in_period["price_variance_pct"].abs() <= 5.0

        kpis["total_contracted_sales"] = len(in_period)
        kpis["compliant_sales"] = int(in_period["is_compliant"].sum())
        kpis["compliance_rate"] = round(in_period["is_compliant"].mean() * 100, 2)
        kpis["avg_price_variance_pct"] = round(in_period["price_variance_pct"].mean(), 2)

        print(f"  Contracted Sales Matched:   {kpis['total_contracted_sales']}")
        print(f"  Compliant Sales:            {kpis['compliant_sales']}")
        print(f"  Compliance Rate:            {kpis['compliance_rate']}%")
        print(f"  Avg Price Variance:         {kpis['avg_price_variance_pct']}%")

        # Save non-compliant records for review
        non_compliant = in_period[~in_period["is_compliant"]]
        if len(non_compliant) > 0:
            non_compliant[["order_id", "customer_id", "sku", "unit_price_usd",
                           "contracted_price_usd", "price_variance_pct"]].to_csv(
                os.path.join(KPI_DIR, "non_compliant_sales.csv"), index=False
            )
            print(f"  Non-compliant records saved: {len(non_compliant)}")
    else:
        print("  No matching contracted sales found in period.")
        kpis["compliance_rate"] = None

    return kpis


# =============================================================================
# MAIN
# =============================================================================
def main():
    print("=" * 65)
    print("  DAXWELL SUPPLY CHAIN - KPI ENGINE")
    print("=" * 65)

    data = load_clean_data()

    all_kpis = {}
    all_kpis["supply_chain"] = compute_supply_chain_kpis(data)
    all_kpis["financial"] = compute_financial_kpis(data)
    all_kpis["operations"] = compute_operations_kpis(data)
    all_kpis["contract_compliance"] = compute_contract_compliance(data)

    # Save all KPIs to JSON
    kpi_path = os.path.join(KPI_DIR, "all_kpis.json")
    with open(kpi_path, "w") as f:
        json.dump(all_kpis, f, indent=2, default=str)
    print(f"\n\n  All KPIs saved to: {kpi_path}")

    print(f"\n{'=' * 65}")
    print(f"  KPI ENGINE COMPLETE")
    print(f"{'=' * 65}\n")


if __name__ == "__main__":
    main()
