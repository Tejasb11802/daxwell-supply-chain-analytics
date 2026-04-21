"""
=============================================================================
STEP 1: SYNTHETIC DATA GENERATOR
=============================================================================
Generates realistic operational data for a disposable products manufacturer
with international supply chain and multi-channel distribution.

Tables Generated:
    1. products.csv        - Product catalog (SKUs across categories)
    2. suppliers.csv       - Overseas manufacturing facilities
    3. purchase_orders.csv - Inbound shipments from suppliers
    4. inventory.csv       - Daily warehouse inventory snapshots
    5. sales_orders.csv    - Outbound sales across 3 channels
    6. contracts.csv       - Institutional customer pricing agreements
    7. customers.csv       - Customer master data

Author: Tejas Prashant Bhanushali
=============================================================================
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import warnings
warnings.filterwarnings('ignore')

# Set seed for reproducibility
np.random.seed(42)

# ── Output directory ─────────────────────────────────────────────────────────
RAW_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "raw")
os.makedirs(RAW_DATA_DIR, exist_ok=True)

# ── Configuration ────────────────────────────────────────────────────────────
START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2025, 3, 31)  # ~2.25 years of data
NUM_DAYS = (END_DATE - START_DATE).days


# =============================================================================
# TABLE 1: PRODUCTS (SKU Catalog)
# =============================================================================
def generate_products():
    """
    Creates a product catalog mimicking Daxwell's actual product lines:
    - Hand Protection (gloves: vinyl, nitrile, poly, latex)
    - Food Service (foil, cutlery, containers, napkins, straws)
    - Healthcare (exam gloves, surgical gloves, face masks)
    - Industrial (aprons, hairnets, shoe covers)
    """
    products = []
    sku_counter = 10000

    categories = {
        "Hand Protection": {
            "subcategories": [
                ("Vinyl Gloves", ["Small", "Medium", "Large", "X-Large"], 8.50, 15.99),
                ("Nitrile Gloves", ["Small", "Medium", "Large", "X-Large"], 12.00, 22.99),
                ("Poly Gloves", ["Small", "Medium", "Large"], 4.50, 9.99),
                ("Vinyl-Nitrile Blend Gloves", ["Medium", "Large", "X-Large"], 10.00, 19.99),
            ]
        },
        "Food Service": {
            "subcategories": [
                ("Heavy Duty Foil Roll", ["Standard", "Wide"], 18.00, 34.99),
                ("Pre-Cut Foil Sheets", ["10x12", "12x14"], 12.00, 24.99),
                ("Heavyweight Forks", ["Wrapped", "Unwrapped"], 6.00, 14.99),
                ("Heavyweight Spoons", ["Wrapped", "Unwrapped"], 6.00, 14.99),
                ("Heavyweight Knives", ["Wrapped", "Unwrapped"], 6.00, 14.99),
                ("Cutlery Kits", ["Fork-Knife-Napkin", "Spork-Straw-Napkin"], 8.00, 18.99),
                ("Hinged Lid Containers", ["Small", "Medium", "Large"], 15.00, 29.99),
                ("Portion Cups", ["2oz", "4oz"], 5.00, 11.99),
                ("Dispenser Napkins", ["Standard"], 7.00, 13.99),
                ("Drinking Straws", ["Standard", "Jumbo"], 3.50, 8.99),
            ]
        },
        "Healthcare": {
            "subcategories": [
                ("Exam Gloves", ["Small", "Medium", "Large", "X-Large"], 14.00, 26.99),
                ("Surgical Gloves", ["6.5", "7.0", "7.5", "8.0"], 25.00, 49.99),
                ("Face Masks", ["Standard", "N95-Style"], 10.00, 24.99),
            ]
        },
        "Industrial": {
            "subcategories": [
                ("Disposable Aprons", ["Standard"], 8.00, 16.99),
                ("Nylon Hairnets", ["Standard", "Large"], 4.00, 9.99),
                ("Shoe Covers", ["Standard", "Anti-Skid"], 6.00, 12.99),
            ]
        }
    }

    for category, details in categories.items():
        for subcat_name, variants, cost_base, price_base in details["subcategories"]:
            for variant in variants:
                sku_counter += 1
                sku = f"DX{sku_counter}"
                product_name = f"{subcat_name} - {variant}"

                # Add realistic cost/price variation
                unit_cost = round(cost_base * np.random.uniform(0.85, 1.15), 2)
                unit_price = round(price_base * np.random.uniform(0.90, 1.10), 2)

                # Units per case (bulk packaging)
                units_per_case = np.random.choice([100, 200, 250, 500, 1000])

                # Weight per case in lbs (for shipping calculations)
                weight_per_case = round(np.random.uniform(5, 35), 1)

                products.append({
                    "sku": sku,
                    "product_name": product_name,
                    "category": category,
                    "subcategory": subcat_name,
                    "variant": variant,
                    "unit_cost_usd": unit_cost,
                    "unit_price_usd": unit_price,
                    "units_per_case": units_per_case,
                    "weight_per_case_lbs": weight_per_case,
                    "is_active": np.random.choice([True, True, True, True, False]),  # 80% active
                    "launch_date": (START_DATE + timedelta(days=np.random.randint(0, 365))).strftime("%Y-%m-%d")
                })

    df = pd.DataFrame(products)
    print(f"  Products: {len(df)} SKUs across {df['category'].nunique()} categories")
    return df


# =============================================================================
# TABLE 2: SUPPLIERS (Manufacturing Facilities)
# =============================================================================
def generate_suppliers():
    """
    Daxwell manufactures in Vietnam (Do Son Industrial Zone, Hai Phong)
    and China (Hebei province). This creates those supplier profiles.
    """
    suppliers = [
        {
            "supplier_id": "SUP001",
            "supplier_name": "Daxwell Co., Ltd (Vietnam)",
            "country": "Vietnam",
            "city": "Hai Phong",
            "facility_type": "Owned",
            "specialization": "Hand Protection",
            "avg_lead_time_days": 35,
            "lead_time_std_days": 5,
            "quality_rating": 4.5,
            "on_time_delivery_rate": 0.88
        },
        {
            "supplier_id": "SUP002",
            "supplier_name": "Daxwell LLC (China - Hebei)",
            "country": "China",
            "city": "Jinzhou, Hebei",
            "facility_type": "Owned",
            "specialization": "Food Service",
            "avg_lead_time_days": 30,
            "lead_time_std_days": 4,
            "quality_rating": 4.2,
            "on_time_delivery_rate": 0.91
        },
        {
            "supplier_id": "SUP003",
            "supplier_name": "Viet Plastic Manufacturing JSC",
            "country": "Vietnam",
            "city": "Ho Chi Minh City",
            "facility_type": "Contract",
            "specialization": "Food Service",
            "avg_lead_time_days": 40,
            "lead_time_std_days": 7,
            "quality_rating": 3.8,
            "on_time_delivery_rate": 0.82
        },
        {
            "supplier_id": "SUP004",
            "supplier_name": "Guangzhou Medical Supplies Co.",
            "country": "China",
            "city": "Guangzhou",
            "facility_type": "Contract",
            "specialization": "Healthcare",
            "avg_lead_time_days": 28,
            "lead_time_std_days": 3,
            "quality_rating": 4.6,
            "on_time_delivery_rate": 0.93
        },
        {
            "supplier_id": "SUP005",
            "supplier_name": "Thai Industrial Products Ltd.",
            "country": "Thailand",
            "city": "Bangkok",
            "facility_type": "Contract",
            "specialization": "Industrial",
            "avg_lead_time_days": 32,
            "lead_time_std_days": 6,
            "quality_rating": 4.0,
            "on_time_delivery_rate": 0.85
        }
    ]

    df = pd.DataFrame(suppliers)
    print(f"  Suppliers: {len(df)} facilities across {df['country'].nunique()} countries")
    return df


# =============================================================================
# TABLE 3: CUSTOMERS (B2B + B2C)
# =============================================================================
def generate_customers():
    """
    Generates a customer base: institutional buyers (hospitals, restaurant
    chains, distributors) and a placeholder for Amazon/DTC consumers.
    """
    customers = []

    # Institutional / B2B customers
    institutional = [
        ("CUST001", "Houston Methodist Hospital", "Healthcare", "Houston, TX", "Institutional"),
        ("CUST002", "Texas Children's Hospital", "Healthcare", "Houston, TX", "Institutional"),
        ("CUST003", "Sysco Corporation", "Distributor", "Houston, TX", "Institutional"),
        ("CUST004", "US Foods", "Distributor", "Rosemont, IL", "Institutional"),
        ("CUST005", "Chick-fil-A Supply", "Restaurant Chain", "Atlanta, GA", "Institutional"),
        ("CUST006", "Whataburger HQ", "Restaurant Chain", "San Antonio, TX", "Institutional"),
        ("CUST007", "HCA Healthcare", "Healthcare", "Nashville, TN", "Institutional"),
        ("CUST008", "Aramark Services", "Facility Services", "Philadelphia, PA", "Institutional"),
        ("CUST009", "Compass Group USA", "Facility Services", "Charlotte, NC", "Institutional"),
        ("CUST010", "McLane Company", "Distributor", "Temple, TX", "Institutional"),
        ("CUST011", "Performance Food Group", "Distributor", "Richmond, VA", "Institutional"),
        ("CUST012", "Memorial Hermann Health", "Healthcare", "Houston, TX", "Institutional"),
        ("CUST013", "Baylor Scott & White", "Healthcare", "Dallas, TX", "Institutional"),
        ("CUST014", "Sodexo USA", "Facility Services", "Gaithersburg, MD", "Institutional"),
        ("CUST015", "Dollar General Supply", "Retail", "Goodlettsville, TN", "Institutional"),
    ]

    for cid, name, industry, location, channel in institutional:
        customers.append({
            "customer_id": cid,
            "customer_name": name,
            "industry": industry,
            "location": location,
            "channel": channel,
            "credit_terms_days": np.random.choice([30, 45, 60]),
            "annual_volume_estimate": np.random.randint(50000, 500000)
        })

    # Amazon and DTC are aggregated as single "customers"
    customers.append({
        "customer_id": "AMZ001",
        "customer_name": "Amazon Marketplace (FBA)",
        "industry": "E-Commerce",
        "location": "Multiple Fulfillment Centers",
        "channel": "Amazon",
        "credit_terms_days": 14,
        "annual_volume_estimate": 800000
    })

    customers.append({
        "customer_id": "DTC001",
        "customer_name": "Daxwell.com Direct",
        "industry": "E-Commerce",
        "location": "Houston, TX",
        "channel": "DTC",
        "credit_terms_days": 0,
        "annual_volume_estimate": 150000
    })

    df = pd.DataFrame(customers)
    print(f"  Customers: {len(df)} ({df[df['channel']=='Institutional'].shape[0]} institutional, "
          f"{df[df['channel']=='Amazon'].shape[0]} Amazon, {df[df['channel']=='DTC'].shape[0]} DTC)")
    return df


# =============================================================================
# TABLE 4: PURCHASE ORDERS (Inbound from Suppliers)
# =============================================================================
def generate_purchase_orders(products_df, suppliers_df):
    """
    Simulates purchase orders placed to overseas factories.
    Each PO has an expected delivery date and an actual delivery date
    (to capture lead time variance - crucial for supply chain analytics).
    """
    purchase_orders = []
    po_counter = 0

    # Map product categories to likely suppliers
    category_supplier_map = {
        "Hand Protection": ["SUP001", "SUP003"],
        "Food Service": ["SUP002", "SUP003"],
        "Healthcare": ["SUP004", "SUP001"],
        "Industrial": ["SUP005", "SUP002"]
    }

    supplier_lookup = suppliers_df.set_index("supplier_id").to_dict("index")

    for day_offset in range(0, NUM_DAYS, 7):  # Weekly PO cycle
        order_date = START_DATE + timedelta(days=day_offset)

        # 3-6 POs per week
        num_pos = np.random.randint(3, 7)

        for _ in range(num_pos):
            po_counter += 1
            product = products_df.sample(1).iloc[0]
            possible_suppliers = category_supplier_map.get(product["category"], ["SUP002"])
            supplier_id = np.random.choice(possible_suppliers)
            supplier = supplier_lookup[supplier_id]

            quantity_cases = np.random.choice([50, 100, 200, 500, 1000, 2000])
            total_cost = round(quantity_cases * product["unit_cost_usd"], 2)

            # Simulate lead time with variance
            actual_lead_time = max(7, int(np.random.normal(
                supplier["avg_lead_time_days"],
                supplier["lead_time_std_days"]
            )))
            expected_delivery = order_date + timedelta(days=supplier["avg_lead_time_days"])
            actual_delivery = order_date + timedelta(days=actual_lead_time)

            # Sometimes shipments have issues
            status_roll = np.random.random()
            if actual_delivery > END_DATE:
                status = "In Transit"
                actual_delivery = None
            elif status_roll < 0.03:
                status = "Cancelled"
                actual_delivery = None
            elif status_roll < 0.06:
                status = "Quality Hold"
            else:
                status = "Delivered"

            # Introduce data quality issues (intentionally - for ETL to catch)
            qty_recorded = quantity_cases
            if np.random.random() < 0.02:  # 2% have recording errors
                qty_recorded = -abs(quantity_cases)  # negative quantity (error)
            if np.random.random() < 0.01:  # 1% have None values
                qty_recorded = None

            purchase_orders.append({
                "po_number": f"PO-{po_counter:06d}",
                "order_date": order_date.strftime("%Y-%m-%d"),
                "sku": product["sku"],
                "supplier_id": supplier_id,
                "quantity_cases": qty_recorded,
                "total_cost_usd": total_cost,
                "expected_delivery_date": expected_delivery.strftime("%Y-%m-%d"),
                "actual_delivery_date": actual_delivery.strftime("%Y-%m-%d") if actual_delivery else None,
                "status": status,
                "shipping_method": np.random.choice(["Ocean Freight", "Ocean Freight", "Ocean Freight", "Air Freight"]),
                "port_of_entry": np.random.choice(["Houston, TX", "Los Angeles, CA", "Savannah, GA"]),
            })

    df = pd.DataFrame(purchase_orders)
    print(f"  Purchase Orders: {len(df)} POs over {NUM_DAYS // 7} weeks")
    print(f"    Status breakdown: {df['status'].value_counts().to_dict()}")
    print(f"    Intentional data issues: {df['quantity_cases'].isna().sum()} nulls, "
          f"{(df['quantity_cases'] < 0).sum() if df['quantity_cases'].dtype != object else 'N/A'} negatives")
    return df


# =============================================================================
# TABLE 5: SALES ORDERS (Outbound to Customers)
# =============================================================================
def generate_sales_orders(products_df, customers_df):
    """
    Generates daily sales transactions across all three channels.
    Includes seasonality patterns:
    - Food service spikes around holidays (Thanksgiving, July 4th, Super Bowl)
    - Healthcare is more stable
    - Amazon has Prime Day and holiday season spikes
    """
    sales_orders = []
    so_counter = 0

    institutional_customers = customers_df[customers_df["channel"] == "Institutional"]["customer_id"].tolist()
    active_products = products_df[products_df["is_active"] == True]

    for day_offset in range(NUM_DAYS):
        current_date = START_DATE + timedelta(days=day_offset)
        month = current_date.month
        day_of_week = current_date.weekday()

        # Skip some weekends for institutional (B2B doesn't order on weekends as much)
        if day_of_week >= 5 and np.random.random() < 0.6:
            institutional_orders_today = 0
        else:
            institutional_orders_today = np.random.randint(3, 10)

        # Seasonality multiplier
        seasonality = 1.0
        if month in [11, 12]:    # Holiday season
            seasonality = 1.45
        elif month in [6, 7]:    # Summer / July 4th
            seasonality = 1.20
        elif month == 2:         # Super Bowl
            seasonality = 1.15
        elif month in [1, 3]:    # Post-holiday slowdown
            seasonality = 0.85

        # ── Institutional (B2B) Orders ──
        for _ in range(institutional_orders_today):
            so_counter += 1
            product = active_products.sample(1).iloc[0]
            customer_id = np.random.choice(institutional_customers)

            quantity = int(np.random.choice([10, 25, 50, 100, 200, 500]) * seasonality)
            # B2B gets volume discounts (10-25% off list)
            discount_pct = np.random.uniform(0.10, 0.25)
            unit_price = round(product["unit_price_usd"] * (1 - discount_pct), 2)

            sales_orders.append({
                "order_id": f"SO-{so_counter:07d}",
                "order_date": current_date.strftime("%Y-%m-%d"),
                "customer_id": customer_id,
                "channel": "Institutional",
                "sku": product["sku"],
                "quantity_cases": quantity,
                "unit_price_usd": unit_price,
                "total_revenue_usd": round(quantity * unit_price, 2),
                "discount_pct": round(discount_pct, 3),
                "payment_status": np.random.choice(
                    ["Paid", "Paid", "Paid", "Pending", "Overdue"],
                    p=[0.60, 0.15, 0.10, 0.10, 0.05]
                ),
                "ship_to_state": np.random.choice(["TX", "GA", "IL", "TN", "PA", "VA", "CA", "FL"]),
            })

        # ── Amazon Orders ──
        amazon_multiplier = seasonality
        if month == 7:  # Prime Day boost
            amazon_multiplier *= 1.3
        if month == 11:  # Black Friday
            amazon_multiplier *= 1.2

        num_amazon_orders = int(np.random.randint(8, 25) * amazon_multiplier)
        for _ in range(num_amazon_orders):
            so_counter += 1
            product = active_products.sample(1).iloc[0]
            quantity = np.random.choice([1, 1, 1, 2, 2, 3, 5])  # consumers buy small

            sales_orders.append({
                "order_id": f"SO-{so_counter:07d}",
                "order_date": current_date.strftime("%Y-%m-%d"),
                "customer_id": "AMZ001",
                "channel": "Amazon",
                "sku": product["sku"],
                "quantity_cases": quantity,
                "unit_price_usd": product["unit_price_usd"],  # full price on Amazon
                "total_revenue_usd": round(quantity * product["unit_price_usd"], 2),
                "discount_pct": 0.0,
                "payment_status": "Paid",
                "ship_to_state": np.random.choice(
                    ["TX", "CA", "NY", "FL", "IL", "PA", "OH", "GA", "NC", "MI"],
                    p=[0.15, 0.18, 0.12, 0.10, 0.08, 0.07, 0.07, 0.06, 0.05, 0.12]
                ),
            })

        # ── DTC Website Orders ──
        num_dtc_orders = int(np.random.randint(1, 6) * seasonality)
        for _ in range(num_dtc_orders):
            so_counter += 1
            product = active_products.sample(1).iloc[0]
            quantity = np.random.choice([1, 1, 2, 2, 3])

            # Occasional website promo codes
            has_promo = np.random.random() < 0.15
            discount = 0.10 if has_promo else 0.0
            unit_price = round(product["unit_price_usd"] * (1 - discount), 2)

            sales_orders.append({
                "order_id": f"SO-{so_counter:07d}",
                "order_date": current_date.strftime("%Y-%m-%d"),
                "customer_id": "DTC001",
                "channel": "DTC",
                "sku": product["sku"],
                "quantity_cases": quantity,
                "unit_price_usd": unit_price,
                "total_revenue_usd": round(quantity * unit_price, 2),
                "discount_pct": round(discount, 3),
                "payment_status": "Paid",
                "ship_to_state": np.random.choice(
                    ["TX", "CA", "NY", "FL", "IL", "PA", "OH"],
                    p=[0.25, 0.15, 0.12, 0.10, 0.10, 0.08, 0.20]
                ),
            })

    # Introduce some data quality issues for ETL to handle
    df = pd.DataFrame(sales_orders)

    # 0.5% duplicate orders (realistic issue)
    num_dupes = int(len(df) * 0.005)
    dupes = df.sample(num_dupes).copy()
    df = pd.concat([df, dupes], ignore_index=True)

    # 1% with missing ship_to_state
    mask = np.random.random(len(df)) < 0.01
    df.loc[mask, "ship_to_state"] = None

    print(f"  Sales Orders: {len(df)} orders ({num_dupes} intentional duplicates)")
    print(f"    Channel breakdown: {df['channel'].value_counts().to_dict()}")
    return df


# =============================================================================
# TABLE 6: CONTRACTS (Institutional Pricing Agreements)
# =============================================================================
def generate_contracts(products_df, customers_df):
    """
    B2B customers have negotiated pricing contracts.
    The data analyst needs to validate that actual sales prices
    match contracted rates (contract compliance).
    """
    contracts = []
    contract_counter = 0

    institutional = customers_df[customers_df["channel"] == "Institutional"]
    active_products = products_df[products_df["is_active"] == True]

    for _, customer in institutional.iterrows():
        # Each institutional customer has contracts for 5-15 products
        num_contracted = np.random.randint(5, 16)
        contracted_products = active_products.sample(min(num_contracted, len(active_products)))

        for _, product in contracted_products.iterrows():
            contract_counter += 1
            start_date = START_DATE + timedelta(days=np.random.randint(0, 180))
            end_date = start_date + timedelta(days=365)

            # Contracted price is 10-30% below list
            discount = np.random.uniform(0.10, 0.30)
            contracted_price = round(product["unit_price_usd"] * (1 - discount), 2)

            # Minimum volume commitment
            min_volume = np.random.choice([100, 250, 500, 1000])

            contracts.append({
                "contract_id": f"CNT-{contract_counter:04d}",
                "customer_id": customer["customer_id"],
                "sku": product["sku"],
                "contracted_price_usd": contracted_price,
                "list_price_usd": product["unit_price_usd"],
                "discount_pct": round(discount, 3),
                "min_annual_volume": min_volume,
                "contract_start": start_date.strftime("%Y-%m-%d"),
                "contract_end": end_date.strftime("%Y-%m-%d"),
                "status": np.random.choice(["Active", "Active", "Active", "Expired", "Pending Renewal"]),
                "auto_renew": np.random.choice([True, False]),
            })

    df = pd.DataFrame(contracts)
    print(f"  Contracts: {len(df)} pricing agreements for "
          f"{df['customer_id'].nunique()} institutional customers")
    return df


# =============================================================================
# TABLE 7: DAILY INVENTORY SNAPSHOTS
# =============================================================================
def generate_inventory(products_df):
    """
    Daily inventory levels at the Houston distribution center.
    This is what drives stockout alerts and reorder decisions.
    """
    inventory_records = []
    active_products = products_df[products_df["is_active"] == True]

    for _, product in active_products.iterrows():
        # Initialize with a starting inventory
        current_stock = np.random.randint(200, 2000)
        safety_stock = np.random.randint(50, 200)
        reorder_point = safety_stock * 2

        # Sample weekly snapshots (daily would be too many rows for demo)
        for week in range(0, NUM_DAYS, 7):
            snapshot_date = START_DATE + timedelta(days=week)
            month = snapshot_date.month

            # Simulate consumption (sales draw down inventory)
            weekly_demand = int(np.random.normal(80, 30))
            if month in [11, 12]:
                weekly_demand = int(weekly_demand * 1.4)
            elif month in [6, 7]:
                weekly_demand = int(weekly_demand * 1.2)

            current_stock = max(0, current_stock - weekly_demand)

            # Simulate replenishment (POs arriving)
            if current_stock < reorder_point and np.random.random() < 0.6:
                replenishment = np.random.choice([200, 500, 1000])
                current_stock += replenishment

            inventory_records.append({
                "snapshot_date": snapshot_date.strftime("%Y-%m-%d"),
                "sku": product["sku"],
                "on_hand_cases": current_stock,
                "safety_stock_level": safety_stock,
                "reorder_point": reorder_point,
                "warehouse_location": "Houston DC",
                "is_below_safety_stock": current_stock < safety_stock,
                "is_stockout": current_stock == 0,
            })

    df = pd.DataFrame(inventory_records)
    print(f"  Inventory: {len(df)} weekly snapshots for {active_products.shape[0]} active SKUs")
    print(f"    Stockout instances: {df['is_stockout'].sum()} "
          f"({round(df['is_stockout'].mean()*100, 1)}%)")
    print(f"    Below safety stock: {df['is_below_safety_stock'].sum()} "
          f"({round(df['is_below_safety_stock'].mean()*100, 1)}%)")
    return df


# =============================================================================
# MAIN: Generate All Tables
# =============================================================================
def main():
    print("=" * 65)
    print("  DAXWELL SUPPLY CHAIN - SYNTHETIC DATA GENERATOR")
    print("=" * 65)
    print(f"\n  Date range: {START_DATE.date()} to {END_DATE.date()} ({NUM_DAYS} days)\n")

    # Generate tables in dependency order
    print("Generating tables...\n")

    products_df = generate_products()
    products_df.to_csv(os.path.join(RAW_DATA_DIR, "products.csv"), index=False)

    suppliers_df = generate_suppliers()
    suppliers_df.to_csv(os.path.join(RAW_DATA_DIR, "suppliers.csv"), index=False)

    customers_df = generate_customers()
    customers_df.to_csv(os.path.join(RAW_DATA_DIR, "customers.csv"), index=False)

    print()  # spacing

    po_df = generate_purchase_orders(products_df, suppliers_df)
    po_df.to_csv(os.path.join(RAW_DATA_DIR, "purchase_orders.csv"), index=False)

    sales_df = generate_sales_orders(products_df, customers_df)
    sales_df.to_csv(os.path.join(RAW_DATA_DIR, "sales_orders.csv"), index=False)

    contracts_df = generate_contracts(products_df, customers_df)
    contracts_df.to_csv(os.path.join(RAW_DATA_DIR, "contracts.csv"), index=False)

    inventory_df = generate_inventory(products_df)
    inventory_df.to_csv(os.path.join(RAW_DATA_DIR, "inventory.csv"), index=False)

    # Summary
    print(f"\n{'=' * 65}")
    print(f"  ALL DATA SAVED TO: {RAW_DATA_DIR}")
    print(f"{'=' * 65}")
    print(f"\n  Files generated:")
    for f in sorted(os.listdir(RAW_DATA_DIR)):
        filepath = os.path.join(RAW_DATA_DIR, f)
        size_mb = os.path.getsize(filepath) / (1024 * 1024)
        print(f"    {f:30s} {size_mb:.2f} MB")

    print(f"\n  Total records across all tables: "
          f"{len(products_df) + len(suppliers_df) + len(customers_df) + len(po_df) + len(sales_df) + len(contracts_df) + len(inventory_df):,}")
    print(f"\n  NOTE: Data includes intentional quality issues")
    print(f"  (nulls, negatives, duplicates) for the ETL pipeline to detect.\n")


if __name__ == "__main__":
    main()
