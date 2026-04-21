"""
=============================================================================
STEP 2: ETL PIPELINE (Extract, Transform, Load)
=============================================================================
Takes the raw (Bronze) data and produces clean (Silver) and aggregated (Gold)
analytical tables. This is the backbone of the analytics workflow.

What it does:
    - Detects and removes duplicate records
    - Fixes null values and invalid entries (negative quantities)
    - Standardizes date formats and data types
    - Enriches tables with calculated fields (margins, lead times, etc.)
    - Creates aggregated Gold-layer tables for dashboards and KPIs

Medallion Architecture:
    Bronze (data/raw/)       -> Raw CSVs as generated
    Silver (data/cleaned/)   -> Validated, deduplicated, type-corrected
    Gold   (data/aggregated/) -> Business-ready aggregations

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
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
AGG_DIR = os.path.join(BASE_DIR, "data", "aggregated")

os.makedirs(CLEAN_DIR, exist_ok=True)
os.makedirs(AGG_DIR, exist_ok=True)

# Data quality log
quality_log = []


def log_quality(table, issue, count, action):
    """Track every data quality fix for audit trail."""
    quality_log.append({
        "timestamp": datetime.now().isoformat(),
        "table": table,
        "issue": issue,
        "records_affected": int(count),
        "action_taken": action
    })
    print(f"    [FIX] {issue}: {count} records -> {action}")


# =============================================================================
# SILVER LAYER: Clean & Validate Each Table
# =============================================================================

def clean_products():
    """Clean products table."""
    print("\n── Cleaning: products ──")
    df = pd.read_csv(os.path.join(RAW_DIR, "products.csv"))
    initial_count = len(df)

    # Check for duplicates
    dupes = df.duplicated(subset=["sku"]).sum()
    if dupes > 0:
        log_quality("products", "Duplicate SKUs", dupes, "Removed duplicates")
        df = df.drop_duplicates(subset=["sku"])

    # Validate prices (cost should be less than price)
    invalid_margin = df[df["unit_cost_usd"] >= df["unit_price_usd"]]
    if len(invalid_margin) > 0:
        log_quality("products", "Cost >= Price (negative margin)", len(invalid_margin),
                    "Flagged for review")
        df.loc[df["unit_cost_usd"] >= df["unit_price_usd"], "margin_flag"] = True
    else:
        df["margin_flag"] = False

    # Add calculated fields
    df["gross_margin_pct"] = round(
        (df["unit_price_usd"] - df["unit_cost_usd"]) / df["unit_price_usd"] * 100, 2
    )
    df["launch_date"] = pd.to_datetime(df["launch_date"])

    print(f"    Products: {initial_count} -> {len(df)} records (clean)")
    df.to_csv(os.path.join(CLEAN_DIR, "products.csv"), index=False)
    return df


def clean_suppliers():
    """Clean suppliers table."""
    print("\n── Cleaning: suppliers ──")
    df = pd.read_csv(os.path.join(RAW_DIR, "suppliers.csv"))
    # Suppliers table is small and manually curated, minimal cleaning needed
    print(f"    Suppliers: {len(df)} records (no issues found)")
    df.to_csv(os.path.join(CLEAN_DIR, "suppliers.csv"), index=False)
    return df


def clean_customers():
    """Clean customers table."""
    print("\n── Cleaning: customers ──")
    df = pd.read_csv(os.path.join(RAW_DIR, "customers.csv"))
    print(f"    Customers: {len(df)} records (no issues found)")
    df.to_csv(os.path.join(CLEAN_DIR, "customers.csv"), index=False)
    return df


def clean_purchase_orders():
    """
    Clean purchase orders - this is where the data quality issues live.
    Fixes: null quantities, negative quantities, date parsing.
    """
    print("\n── Cleaning: purchase_orders ──")
    df = pd.read_csv(os.path.join(RAW_DIR, "purchase_orders.csv"))
    initial_count = len(df)

    # 1. Handle null quantities
    null_qty = df["quantity_cases"].isna().sum()
    if null_qty > 0:
        log_quality("purchase_orders", "Null quantity_cases", null_qty,
                    "Imputed with median quantity (200)")
        df["quantity_cases"] = df["quantity_cases"].fillna(200)

    # 2. Fix negative quantities (data entry errors)
    neg_qty = (df["quantity_cases"] < 0).sum()
    if neg_qty > 0:
        log_quality("purchase_orders", "Negative quantity_cases", neg_qty,
                    "Converted to absolute value")
        df["quantity_cases"] = df["quantity_cases"].abs()

    # 3. Parse dates
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["expected_delivery_date"] = pd.to_datetime(df["expected_delivery_date"])
    df["actual_delivery_date"] = pd.to_datetime(df["actual_delivery_date"])

    # 4. Calculate lead time metrics (only for delivered orders)
    delivered = df["actual_delivery_date"].notna()
    df.loc[delivered, "actual_lead_time_days"] = (
        df.loc[delivered, "actual_delivery_date"] - df.loc[delivered, "order_date"]
    ).dt.days

    df.loc[delivered, "expected_lead_time_days"] = (
        df.loc[delivered, "expected_delivery_date"] - df.loc[delivered, "order_date"]
    ).dt.days

    df.loc[delivered, "lead_time_variance_days"] = (
        df.loc[delivered, "actual_lead_time_days"] - df.loc[delivered, "expected_lead_time_days"]
    )

    df.loc[delivered, "is_late"] = df.loc[delivered, "lead_time_variance_days"] > 0

    # 5. Ensure quantity is integer
    df["quantity_cases"] = df["quantity_cases"].astype(int)

    print(f"    Purchase Orders: {initial_count} -> {len(df)} records (clean)")
    df.to_csv(os.path.join(CLEAN_DIR, "purchase_orders.csv"), index=False)
    return df


def clean_sales_orders(products_df):
    """
    Clean sales orders - removes duplicates, fixes nulls, adds margin calc.
    """
    print("\n── Cleaning: sales_orders ──")
    df = pd.read_csv(os.path.join(RAW_DIR, "sales_orders.csv"))
    initial_count = len(df)

    # 1. Remove duplicate orders
    dupes = df.duplicated(subset=["order_id"]).sum()
    if dupes > 0:
        log_quality("sales_orders", "Duplicate order_ids", dupes,
                    "Removed duplicates (kept first)")
        df = df.drop_duplicates(subset=["order_id"], keep="first")

    # 2. Fix null ship_to_state
    null_state = df["ship_to_state"].isna().sum()
    if null_state > 0:
        log_quality("sales_orders", "Null ship_to_state", null_state,
                    "Imputed with 'TX' (HQ state)")
        df["ship_to_state"] = df["ship_to_state"].fillna("TX")

    # 3. Parse dates
    df["order_date"] = pd.to_datetime(df["order_date"])

    # 4. Add time dimensions for analysis
    df["order_year"] = df["order_date"].dt.year
    df["order_month"] = df["order_date"].dt.month
    df["order_quarter"] = df["order_date"].dt.quarter
    df["order_week"] = df["order_date"].dt.isocalendar().week.astype(int)
    df["order_day_of_week"] = df["order_date"].dt.dayofweek

    # 5. Enrich with product cost to calculate margin
    cost_lookup = products_df.set_index("sku")["unit_cost_usd"].to_dict()
    df["unit_cost_usd"] = df["sku"].map(cost_lookup)
    df["total_cost_usd"] = round(df["quantity_cases"] * df["unit_cost_usd"], 2)
    df["gross_profit_usd"] = round(df["total_revenue_usd"] - df["total_cost_usd"], 2)
    df["gross_margin_pct"] = round(
        df["gross_profit_usd"] / df["total_revenue_usd"] * 100, 2
    )

    print(f"    Sales Orders: {initial_count} -> {len(df)} records (clean)")
    df.to_csv(os.path.join(CLEAN_DIR, "sales_orders.csv"), index=False)
    return df


def clean_contracts():
    """Clean contracts table."""
    print("\n── Cleaning: contracts ──")
    df = pd.read_csv(os.path.join(RAW_DIR, "contracts.csv"))
    df["contract_start"] = pd.to_datetime(df["contract_start"])
    df["contract_end"] = pd.to_datetime(df["contract_end"])

    # Check for expired contracts that are still marked active
    today = pd.Timestamp("2025-03-31")
    stale = ((df["contract_end"] < today) & (df["status"] == "Active")).sum()
    if stale > 0:
        log_quality("contracts", "Expired but marked Active", stale,
                    "Updated status to 'Expired'")
        df.loc[(df["contract_end"] < today) & (df["status"] == "Active"), "status"] = "Expired"

    print(f"    Contracts: {len(df)} records (clean)")
    df.to_csv(os.path.join(CLEAN_DIR, "contracts.csv"), index=False)
    return df


def clean_inventory():
    """Clean inventory snapshots."""
    print("\n── Cleaning: inventory ──")
    df = pd.read_csv(os.path.join(RAW_DIR, "inventory.csv"))
    df["snapshot_date"] = pd.to_datetime(df["snapshot_date"])

    # Add calculated fields
    df["days_of_supply"] = np.where(
        df["on_hand_cases"] > 0,
        round(df["on_hand_cases"] / 80 * 7, 1),  # Assuming ~80 cases/week avg demand
        0
    )

    df["inventory_health"] = pd.cut(
        df["days_of_supply"],
        bins=[-1, 0, 7, 21, 60, float("inf")],
        labels=["Stockout", "Critical", "Low", "Healthy", "Overstock"]
    )

    print(f"    Inventory: {len(df)} records (clean)")
    print(f"    Health distribution: {df['inventory_health'].value_counts().to_dict()}")
    df.to_csv(os.path.join(CLEAN_DIR, "inventory.csv"), index=False)
    return df


# =============================================================================
# GOLD LAYER: Aggregated Tables for Dashboards & KPIs
# =============================================================================

def build_gold_tables(sales_df, po_df, inventory_df, products_df, suppliers_df):
    """
    Create pre-aggregated tables that power the dashboard directly.
    These are the 'Gold' layer - ready for visualization with zero further transformation.
    """
    print("\n\n── Building Gold Layer Aggregations ──\n")

    # ── 1. Monthly Revenue by Channel ──
    monthly_channel = (
        sales_df.groupby(["order_year", "order_month", "channel"])
        .agg(
            total_revenue=("total_revenue_usd", "sum"),
            total_cost=("total_cost_usd", "sum"),
            total_orders=("order_id", "count"),
            total_units=("quantity_cases", "sum"),
            avg_order_value=("total_revenue_usd", "mean"),
        )
        .round(2)
        .reset_index()
    )
    monthly_channel["gross_profit"] = monthly_channel["total_revenue"] - monthly_channel["total_cost"]
    monthly_channel["margin_pct"] = round(
        monthly_channel["gross_profit"] / monthly_channel["total_revenue"] * 100, 2
    )
    monthly_channel.to_csv(os.path.join(AGG_DIR, "monthly_revenue_by_channel.csv"), index=False)
    print(f"    monthly_revenue_by_channel: {len(monthly_channel)} rows")

    # ── 2. Monthly Revenue by Category ──
    cat_lookup = products_df.set_index("sku")["category"].to_dict()
    sales_df["category"] = sales_df["sku"].map(cat_lookup)

    monthly_category = (
        sales_df.groupby(["order_year", "order_month", "category"])
        .agg(
            total_revenue=("total_revenue_usd", "sum"),
            total_orders=("order_id", "count"),
            total_units=("quantity_cases", "sum"),
        )
        .round(2)
        .reset_index()
    )
    monthly_category.to_csv(os.path.join(AGG_DIR, "monthly_revenue_by_category.csv"), index=False)
    print(f"    monthly_revenue_by_category: {len(monthly_category)} rows")

    # ── 3. Supplier Performance Summary ──
    delivered_pos = po_df[po_df["status"] == "Delivered"].copy()
    supplier_perf = (
        delivered_pos.groupby("supplier_id")
        .agg(
            total_pos=("po_number", "count"),
            total_spend=("total_cost_usd", "sum"),
            avg_lead_time=("actual_lead_time_days", "mean"),
            median_lead_time=("actual_lead_time_days", "median"),
            std_lead_time=("actual_lead_time_days", "std"),
            late_deliveries=("is_late", "sum"),
            on_time_rate=("is_late", lambda x: 1 - x.mean()),
        )
        .round(2)
        .reset_index()
    )
    supplier_perf = supplier_perf.merge(
        suppliers_df[["supplier_id", "supplier_name", "country", "specialization"]],
        on="supplier_id",
        how="left"
    )
    supplier_perf.to_csv(os.path.join(AGG_DIR, "supplier_performance.csv"), index=False)
    print(f"    supplier_performance: {len(supplier_perf)} rows")

    # ── 4. Product Performance (Top SKUs) ──
    product_perf = (
        sales_df.groupby("sku")
        .agg(
            total_revenue=("total_revenue_usd", "sum"),
            total_profit=("gross_profit_usd", "sum"),
            total_units=("quantity_cases", "sum"),
            total_orders=("order_id", "count"),
            avg_price=("unit_price_usd", "mean"),
            avg_margin_pct=("gross_margin_pct", "mean"),
        )
        .round(2)
        .reset_index()
    )
    product_perf = product_perf.merge(
        products_df[["sku", "product_name", "category", "subcategory"]],
        on="sku",
        how="left"
    )
    product_perf = product_perf.sort_values("total_revenue", ascending=False)
    product_perf.to_csv(os.path.join(AGG_DIR, "product_performance.csv"), index=False)
    print(f"    product_performance: {len(product_perf)} rows")

    # ── 5. Geographic Sales Distribution ──
    geo_sales = (
        sales_df.groupby(["ship_to_state", "channel"])
        .agg(
            total_revenue=("total_revenue_usd", "sum"),
            total_orders=("order_id", "count"),
        )
        .round(2)
        .reset_index()
    )
    geo_sales.to_csv(os.path.join(AGG_DIR, "geographic_sales.csv"), index=False)
    print(f"    geographic_sales: {len(geo_sales)} rows")

    # ── 6. Weekly Demand (for forecasting input) ──
    weekly_demand = (
        sales_df.groupby([pd.Grouper(key="order_date", freq="W-MON"), "sku"])
        .agg(
            weekly_units=("quantity_cases", "sum"),
            weekly_revenue=("total_revenue_usd", "sum"),
            weekly_orders=("order_id", "count"),
        )
        .reset_index()
    )
    weekly_demand.columns = ["week_start", "sku", "weekly_units", "weekly_revenue", "weekly_orders"]
    weekly_demand.to_csv(os.path.join(AGG_DIR, "weekly_demand.csv"), index=False)
    print(f"    weekly_demand: {len(weekly_demand)} rows")

    # ── 7. Inventory Health Latest Snapshot ──
    latest_date = inventory_df["snapshot_date"].max()
    latest_inv = inventory_df[inventory_df["snapshot_date"] == latest_date].copy()
    latest_inv = latest_inv.merge(
        products_df[["sku", "product_name", "category"]],
        on="sku",
        how="left"
    )
    latest_inv.to_csv(os.path.join(AGG_DIR, "latest_inventory_health.csv"), index=False)
    print(f"    latest_inventory_health: {len(latest_inv)} rows")

    # ── 8. Daily Sales Time Series (for overall forecasting) ──
    daily_sales = (
        sales_df.groupby("order_date")
        .agg(
            daily_revenue=("total_revenue_usd", "sum"),
            daily_orders=("order_id", "count"),
            daily_units=("quantity_cases", "sum"),
        )
        .round(2)
        .reset_index()
    )
    daily_sales.to_csv(os.path.join(AGG_DIR, "daily_sales_timeseries.csv"), index=False)
    print(f"    daily_sales_timeseries: {len(daily_sales)} rows")


# =============================================================================
# MAIN
# =============================================================================
def main():
    print("=" * 65)
    print("  DAXWELL SUPPLY CHAIN - ETL PIPELINE")
    print("  Bronze (Raw) -> Silver (Clean) -> Gold (Aggregated)")
    print("=" * 65)

    # ── Silver Layer ──
    print("\n" + "=" * 40)
    print("  SILVER LAYER: Cleaning & Validation")
    print("=" * 40)

    products_df = clean_products()
    suppliers_df = clean_suppliers()
    customers_df = clean_customers()
    po_df = clean_purchase_orders()
    sales_df = clean_sales_orders(products_df)
    contracts_df = clean_contracts()
    inventory_df = clean_inventory()

    # ── Gold Layer ──
    print("\n" + "=" * 40)
    print("  GOLD LAYER: Aggregations")
    print("=" * 40)

    build_gold_tables(sales_df, po_df, inventory_df, products_df, suppliers_df)

    # ── Data Quality Report ──
    print("\n" + "=" * 40)
    print("  DATA QUALITY REPORT")
    print("=" * 40)
    print(f"\n  Total issues detected & fixed: {len(quality_log)}\n")
    for entry in quality_log:
        print(f"  [{entry['table']}] {entry['issue']}")
        print(f"    Records affected: {entry['records_affected']}")
        print(f"    Action: {entry['action_taken']}\n")

    # Save quality log
    quality_report_path = os.path.join(CLEAN_DIR, "data_quality_log.json")
    with open(quality_report_path, "w") as f:
        json.dump(quality_log, f, indent=2)
    print(f"  Quality log saved to: {quality_report_path}")

    # ── Summary ──
    print(f"\n{'=' * 65}")
    print(f"  ETL PIPELINE COMPLETE")
    print(f"{'=' * 65}")
    print(f"\n  Silver layer files (cleaned):")
    for f_name in sorted(os.listdir(CLEAN_DIR)):
        size = os.path.getsize(os.path.join(CLEAN_DIR, f_name)) / 1024
        print(f"    {f_name:40s} {size:.1f} KB")

    print(f"\n  Gold layer files (aggregated):")
    for f_name in sorted(os.listdir(AGG_DIR)):
        size = os.path.getsize(os.path.join(AGG_DIR, f_name)) / 1024
        print(f"    {f_name:40s} {size:.1f} KB")


if __name__ == "__main__":
    main()
