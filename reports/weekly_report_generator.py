"""
=============================================================================
WEEKLY REPORT GENERATOR
=============================================================================
Generates a text-based weekly analytics summary with key metrics,
trends, and action items. In production, this would be scheduled via
Airflow/cron and emailed to stakeholders.

Author: Tejas Prashant Bhanushali
=============================================================================
"""

import pandas as pd
import json
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
AGG_DIR = os.path.join(BASE_DIR, "data", "aggregated")
KPI_DIR = os.path.join(BASE_DIR, "data", "kpis")
ANOMALY_DIR = os.path.join(BASE_DIR, "data", "anomalies")
REPORT_DIR = os.path.join(BASE_DIR, "reports", "output")
os.makedirs(REPORT_DIR, exist_ok=True)


def generate_report():
    """Generate weekly analytics report."""

    report_date = datetime.now().strftime("%Y-%m-%d")
    lines = []

    def add(text=""):
        lines.append(text)

    # ── Header ──
    add("=" * 70)
    add("  DAXWELL SUPPLY CHAIN ANALYTICS - WEEKLY REPORT")
    add(f"  Report Date: {report_date}")
    add("=" * 70)

    # ── Load KPIs ──
    kpi_path = os.path.join(KPI_DIR, "all_kpis.json")
    if os.path.exists(kpi_path):
        with open(kpi_path) as f:
            kpis = json.load(f)
    else:
        add("\n  ERROR: KPIs not computed. Run 03_kpi_engine.py first.\n")
        return "\n".join(lines)

    fin = kpis.get("financial", {})
    sc = kpis.get("supply_chain", {})
    ops = kpis.get("operations", {})
    cc = kpis.get("contract_compliance", {})

    # ── Section 1: Financial Summary ──
    add("\n" + "-" * 70)
    add("  1. FINANCIAL SUMMARY")
    add("-" * 70)
    add(f"\n  Total Revenue (All Time):       ${fin.get('total_revenue', 0):>14,.2f}")
    add(f"  Total Gross Profit:             ${fin.get('total_gross_profit', 0):>14,.2f}")
    add(f"  Overall Gross Margin:           {fin.get('overall_gross_margin_pct', 0):>13}%")
    add(f"  MoM Revenue Growth:             {fin.get('mom_revenue_growth_pct', 'N/A'):>13}%")
    add(f"\n  Revenue by Channel:")
    add(f"    Amazon:                       ${fin.get('revenue_amazon', 0):>14,.2f}")
    add(f"    Institutional:                ${fin.get('revenue_institutional', 0):>14,.2f}")
    add(f"    DTC:                          ${fin.get('revenue_dtc', 0):>14,.2f}")
    add(f"\n  Avg Order Value:")
    add(f"    Amazon:                       ${fin.get('aov_amazon', 0):>14,.2f}")
    add(f"    Institutional:                ${fin.get('aov_institutional', 0):>14,.2f}")
    add(f"    DTC:                          ${fin.get('aov_dtc', 0):>14,.2f}")
    add(f"\n  Overdue Revenue:                ${fin.get('overdue_revenue', 0):>14,.2f}"
        f"  ({fin.get('overdue_pct', 0)}%)")

    # ── Section 2: Supply Chain ──
    add("\n" + "-" * 70)
    add("  2. SUPPLY CHAIN PERFORMANCE")
    add("-" * 70)
    add(f"\n  On-Time Delivery Rate:          {sc.get('on_time_delivery_rate', 0):>13}%")
    add(f"  Avg Lead Time:                  {sc.get('avg_lead_time_days', 0):>11} days")
    add(f"  Lead Time Variability:          {sc.get('lead_time_std_days', 0):>11} days (std)")
    add(f"  PO Cancellation Rate:           {sc.get('po_cancellation_rate', 0):>13}%")
    add(f"  Quality Hold Rate:              {sc.get('quality_hold_rate', 0):>13}%")
    add(f"  Ocean Freight Spend Share:      {sc.get('ocean_freight_pct', 0):>13}%")

    # Supplier scorecard
    scorecard_path = os.path.join(KPI_DIR, "supplier_scorecard.csv")
    if os.path.exists(scorecard_path):
        sc_df = pd.read_csv(scorecard_path)
        add(f"\n  Supplier Rankings (by On-Time %):")
        for _, row in sc_df.iterrows():
            name = str(row.get("supplier_name", "Unknown"))[:35]
            otd = row.get("on_time_pct", 0)
            lt = row.get("avg_lead_time", 0)
            add(f"    {name:35s}  OTD: {otd:>6}%  Avg Lead: {lt:>5} days")

    # ── Section 3: Operations ──
    add("\n" + "-" * 70)
    add("  3. OPERATIONS")
    add("-" * 70)
    add(f"\n  Current Stockout Rate:          {ops.get('current_stockout_rate', 0):>13}%")
    add(f"  Below Safety Stock Rate:        {ops.get('below_safety_stock_rate', 0):>13}%")
    add(f"  Avg Days of Supply:             {ops.get('avg_days_of_supply', 0):>11} days")
    add(f"  Inventory Turnover:             {ops.get('inventory_turnover', 0):>13}x")
    add(f"  Orders Per Day:                 {ops.get('orders_per_day', 0):>13}")

    # ── Section 4: Contract Compliance ──
    add("\n" + "-" * 70)
    add("  4. CONTRACT COMPLIANCE")
    add("-" * 70)
    if cc.get("compliance_rate") is not None:
        add(f"\n  Total Contracted Sales:         {cc.get('total_contracted_sales', 0):>13}")
        add(f"  Compliance Rate:                {cc.get('compliance_rate', 0):>13}%")
        add(f"  Avg Price Variance:             {cc.get('avg_price_variance_pct', 0):>13}%")
    else:
        add("\n  No contract compliance data available for this period.")

    # ── Section 5: Alerts & Anomalies ──
    add("\n" + "-" * 70)
    add("  5. ALERTS & ANOMALIES")
    add("-" * 70)

    alert_path = os.path.join(ANOMALY_DIR, "alert_summary.json")
    if os.path.exists(alert_path):
        with open(alert_path) as f:
            alerts = json.load(f)
        add(f"\n  Total Anomalies Detected:       {alerts.get('total_alerts', 0):>13}")
        add(f"  Critical / High Severity:       {alerts.get('critical_alerts', 0):>13}")
    else:
        add("\n  No anomaly data available. Run 05_anomaly_detection.py.")

    # Inventory risk highlights
    risk_path = os.path.join(ANOMALY_DIR, "inventory_risk_assessment.csv")
    if os.path.exists(risk_path):
        risk = pd.read_csv(risk_path)
        critical_risk = risk[risk["risk_level"].isin(["STOCKOUT", "CRITICAL"])]
        if len(critical_risk) > 0:
            add(f"\n  CRITICAL INVENTORY ALERTS ({len(critical_risk)} SKUs):")
            for _, row in critical_risk.iterrows():
                add(f"    [{row['risk_level']:8s}] {row['product_name'][:30]:30s} "
                    f"Stock: {row['current_stock']:>5}  Action: {row['recommended_action'][:50]}")

    # ── Section 6: Action Items ──
    add("\n" + "-" * 70)
    add("  6. RECOMMENDED ACTIONS")
    add("-" * 70)

    actions = []
    if sc.get("on_time_delivery_rate", 100) < 85:
        actions.append("Review underperforming suppliers; consider backup sourcing")
    if ops.get("current_stockout_rate", 0) > 2:
        actions.append("Address stockout SKUs with expedited purchase orders")
    if fin.get("overdue_pct", 0) > 3:
        actions.append("Escalate overdue accounts to collections team")
    if cc.get("compliance_rate", 100) is not None and cc.get("compliance_rate", 100) < 90:
        actions.append("Audit non-compliant contract pricing with sales team")
    if not actions:
        actions.append("No urgent actions required. Continue monitoring.")

    for i, action in enumerate(actions, 1):
        add(f"\n  {i}. {action}")

    # ── Footer ──
    add("\n" + "=" * 70)
    add("  END OF REPORT")
    add(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    add(f"  Pipeline: 01_generate -> 02_etl -> 03_kpi -> 04_forecast -> 05_anomaly")
    add("=" * 70)

    report_text = "\n".join(lines)

    # Save report
    report_path = os.path.join(REPORT_DIR, f"weekly_report_{report_date}.txt")
    with open(report_path, "w") as f:
        f.write(report_text)

    print(report_text)
    print(f"\n  Report saved to: {report_path}")

    return report_text


if __name__ == "__main__":
    generate_report()
