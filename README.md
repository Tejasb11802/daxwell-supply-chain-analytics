# 📦 Supply Chain & Inventory Analytics Pipeline

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.0+-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-KPI%20Engine-4479A1?style=for-the-badge&logo=postgresql&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Visualizations-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)

**An end-to-end data analytics pipeline for a multinational disposable products manufacturer.**  
Covers synthetic data generation · ETL · KPI computation · demand forecasting · anomaly detection · interactive dashboard.

[Pipeline Architecture](#pipeline-architecture) · [How to Run](#how-to-run) · [Dashboard](#dashboard) · [SQL Queries](#sql-kpi-engine)

</div>

---

## Business Context

This project simulates the full analytics stack for a **vertically-integrated, multinational single-use products company** — modeled after a real Houston-based manufacturer that sources from overseas factories and distributes across three channels.

| Layer | Details |
|---|---|
| **Manufacturing** | Factories in Vietnam and China |
| **Distribution** | Houston, TX warehouse (cross-docking) |
| **Sales Channels** | Amazon (B2C) · Institutional/Wholesale (B2B) · Direct-to-Consumer (DTC) |
| **Product Lines** | Hand Protection · Food Service · Healthcare · Industrial |

**The business questions this pipeline answers:**

- *Are we running out of stock on key SKUs before the next shipment arrives?*
- *Which channel drives the most revenue and margin — Amazon, hospitals, or our own website?*
- *Is our Vietnam factory shipping on time, or are lead times creeping up?*
- *How much of each category should we order from our factories next quarter?*
- *Are institutional customers being charged their contracted prices?*

---

## Pipeline Architecture

```
Raw Data (Bronze)
      │
      ▼
┌─────────────────────────────────────┐
│  01  SYNTHETIC DATA GENERATOR       │  7 tables · 26,000+ records · 820 days
│      products / suppliers /         │  Intentional data quality issues planted
│      customers / POs / sales /      │  (nulls, negatives, dupes) for ETL to catch
│      contracts / inventory          │
└────────────────┬────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────┐
│  02  ETL PIPELINE                   │  Bronze → Silver → Gold
│      Deduplication · Null imputation│  Medallion architecture
│      Type casting · Margin calc     │  Data quality audit log produced
│      Date parsing · Enrichment      │
└────────────────┬────────────────────┘
                 │
        ┌────────┴────────┐
        ▼                 ▼
┌───────────────┐  ┌──────────────────┐
│  03  KPI      │  │  04  DEMAND      │
│  ENGINE       │  │  FORECASTING     │
│  25+ KPIs     │  │  90-day revenue  │
│  SQL queries  │  │  13-wk category  │
│  Finance /    │  │  3-mo channel    │
│  Supply Chain │  │  MAPE backtest   │
│  / Operations │  └──────────────────┘
└───────────────┘
        │
        ▼
┌─────────────────────────────────────┐
│  05  ANOMALY DETECTION              │  Z-score based (±2.5σ threshold)
│      Sales spikes & drops           │  67 anomalies flagged
│      Supplier lead time outliers    │  6 critical alerts surfaced
│      Inventory stockout risk pred.  │
└────────────────┬────────────────────┘
                 │
        ┌────────┴────────┐
        ▼                 ▼
┌───────────────┐  ┌──────────────────┐
│  STREAMLIT    │  │  WEEKLY REPORT   │
│  DASHBOARD    │  │  GENERATOR       │
│  6 pages      │  │  Auto-generates  │
│  Interactive  │  │  exec summary +  │
│  Plotly viz   │  │  action items    │
└───────────────┘  └──────────────────┘
```

---

## Key Results

| Metric | Value |
|---|---|
| Total Revenue Computed | **$12.4M** |
| Gross Margin | **42.5%** |
| Forecast Accuracy (MAPE backtest) | **~70%** |
| Anomalies Detected | **67** (6 critical) |
| Records Processed | **26,000+** |
| Data Issues Auto-Fixed | **5** (nulls, negatives, dupes, stale contracts) |
| KPIs Computed | **25+** |
| Full Pipeline Runtime | **~14 seconds** |

---

## Project Structure

```
daxwell-supply-chain-analytics/
│
├── run_all.py                          ← One command runs the entire pipeline
│
├── scripts/
│   ├── 01_generate_data.py             ← Synthetic dataset generator (7 tables)
│   ├── 02_etl_pipeline.py              ← ETL: Bronze → Silver → Gold layers
│   ├── 03_kpi_engine.py                ← KPI computation (25+ metrics, 4 domains)
│   ├── 04_demand_forecast.py           ← Time-series forecasting (3 forecasts)
│   └── 05_anomaly_detection.py         ← Z-score anomaly flagging
│
├── sql/
│   └── kpi_queries.sql                 ← 10 SQL KPIs with window functions & CTEs
│
├── dashboard/
│   └── app.py                          ← Streamlit interactive dashboard (6 pages)
│
├── reports/
│   └── weekly_report_generator.py      ← Automated executive summary
│
├── data/
│   ├── raw/                            ← Bronze: raw generated CSVs
│   ├── cleaned/                        ← Silver: validated & enriched
│   ├── aggregated/                     ← Gold: dashboard-ready aggregations
│   ├── kpis/                           ← KPI JSON + supplier scorecards
│   ├── forecasts/                      ← Forecast CSVs + actual vs forecast
│   └── anomalies/                      ← Anomaly reports + alert summary
│
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Data Model

Seven tables simulating a real manufacturing and distribution company:

| Table | Records | Description |
|---|---|---|
| `products.csv` | 49 SKUs | 4 product categories with cost, price, and margin per SKU |
| `suppliers.csv` | 5 | Overseas manufacturing facilities in Vietnam, China, Thailand |
| `customers.csv` | 17 | Hospitals, distributors, restaurant chains, Amazon, DTC |
| `purchase_orders.csv` | ~525 | Inbound POs with expected vs actual delivery dates |
| `sales_orders.csv` | ~21,000 | Transactions across all three sales channels |
| `contracts.csv` | 150 | Negotiated pricing agreements for institutional buyers |
| `inventory.csv` | ~4,700 | Weekly warehouse snapshots with safety stock thresholds |

> **Built-in data quality issues** — 2% of POs have null or negative quantities; sales have 0.5% duplicates and 1% null states. The ETL pipeline detects and fixes all of them, logging every change with timestamp and action taken.

---

## How to Run

### 1. Clone and install
```bash
git clone https://github.com/Tejasb11802/daxwell-supply-chain-analytics.git
cd daxwell-supply-chain-analytics
pip install -r requirements.txt
```

### 2. Run the full pipeline
```bash
python run_all.py
```

Runs all 6 steps in sequence. Takes approximately 15 seconds.

### 3. Launch the dashboard
```bash
streamlit run dashboard/app.py
```

### Run individual steps
```bash
python scripts/01_generate_data.py          # Generate synthetic data
python scripts/02_etl_pipeline.py           # Run ETL
python scripts/03_kpi_engine.py             # Compute KPIs
python scripts/04_demand_forecast.py        # Run forecasting
python scripts/05_anomaly_detection.py      # Detect anomalies
python reports/weekly_report_generator.py   # Generate weekly report
```

---

## Dashboard

Six pages built with Streamlit and Plotly:

| Page | What it shows |
|---|---|
| 📊 **Executive Summary** | KPI scorecards, revenue trend by channel, category breakdown, alert banner |
| 💰 **Revenue Analytics** | Monthly channel revenue bars, product profitability table, state-level distribution |
| 🚚 **Supply Chain** | Supplier on-time delivery scorecard, lead time box plots, spend breakdown |
| 📦 **Inventory Health** | Stockout risk heatmap, health distribution, SKU-level reorder recommendations |
| 🔮 **Demand Forecast** | Actual vs forecast chart, channel projections, category weekly demand lines |
| ⚠️ **Anomaly Alerts** | Z-score anomaly table, supplier delay flags, critical inventory action items |

---

## SQL KPI Engine

`sql/kpi_queries.sql` contains 10 production-grade analytical queries:

| Query | Technique |
|---|---|
| Revenue by channel with YoY growth | `LAG()` window function |
| Top 10 products by gross profit | `JOIN` + conditional aggregation |
| Supplier performance scorecard | `STDDEV()` + `CASE WHEN` |
| Inventory health dashboard | Multi-step `WITH` CTE |
| Contract compliance analysis | `JOIN` across 4 tables |
| Customer lifetime value | Date arithmetic + grouping |
| Seasonality index | `CROSS JOIN` + ratio calculation |
| Geographic revenue concentration | `SUM OVER()` for share % |
| Monthly PO spend trend | Multi-dimension grouping |
| Daily anomaly detection | Rolling Z-score in pure SQL |

Sample — **Inventory Health with Dynamic Demand:**
```sql
WITH latest_inventory AS (
    SELECT * FROM inventory
    WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM inventory)
),
avg_weekly_demand AS (
    SELECT sku,
           ROUND(AVG(weekly_units), 1) AS avg_weekly_units
    FROM (
        SELECT sku,
               DATE_TRUNC('week', order_date) AS week_start,
               SUM(quantity_cases) AS weekly_units
        FROM sales_orders
        WHERE order_date >= CURRENT_DATE - INTERVAL '90 days'
        GROUP BY sku, DATE_TRUNC('week', order_date)
    ) weekly
    GROUP BY sku
)
SELECT inv.sku, p.product_name,
       ROUND(inv.on_hand_cases / NULLIF(dem.avg_weekly_units, 0), 1) AS weeks_of_supply,
       CASE
           WHEN inv.on_hand_cases = 0 THEN 'STOCKOUT'
           WHEN inv.on_hand_cases < inv.safety_stock_level THEN 'CRITICAL'
           WHEN inv.on_hand_cases < inv.reorder_point THEN 'REORDER'
           ELSE 'HEALTHY'
       END AS inventory_status
FROM latest_inventory inv
JOIN products p ON inv.sku = p.sku
LEFT JOIN avg_weekly_demand dem ON inv.sku = dem.sku
ORDER BY weeks_of_supply ASC;
```

---

## Demand Forecasting

Auto-detects the best available engine at runtime — no configuration needed:

```
Priority 1 → Facebook Prophet    (pip install prophet)      Best accuracy
Priority 2 → Holt-Winters        (pip install statsmodels)  Good accuracy
Priority 3 → Pure NumPy fallback (built-in)                 Always works
```

**Backtest (walk-forward validation on held-out weeks):**

| Metric | Value |
|---|---|
| Validation method | Walk-forward (4 folds) |
| Average MAPE | ~30% |
| Forecast accuracy | ~70% |

**Three forecast outputs generated:**
1. **Daily revenue** — 90-day forward, with confidence intervals
2. **Weekly units by category** — 13-week horizon per product line
3. **Monthly channel revenue** — 3-month projection per channel

---

## Anomaly Detection

Rolling Z-score method (30-day window, threshold = ±2.5σ) applied to:

| Signal | What gets flagged |
|---|---|
| Daily revenue | Spikes and drops vs rolling 30-day trend |
| Daily order volume | Unusual transaction velocity |
| Supplier lead times | Per-supplier delays beyond normal variance |
| Inventory levels | SKUs trending toward stockout within 2 weeks |

**Risk levels:** `LOW` → `MEDIUM` → `HIGH` → `CRITICAL` → `STOCKOUT`  
Each critical item includes a recommended action (e.g., *"Place expedited PO for 600 cases immediately"*).

---

## Tech Stack

| Tool | Role |
|---|---|
| **Python 3.10+** | Core language |
| **Pandas** | Data manipulation, ETL, aggregations |
| **NumPy** | Statistics, Z-scores, forecasting fallback |
| **Streamlit** | Interactive web dashboard |
| **Plotly** | All charts and visualizations |
| **Prophet** *(optional)* | Best-accuracy time-series forecasting |
| **statsmodels** *(optional)* | Holt-Winters exponential smoothing |
| **SQL** | 10 KPI queries — portable ANSI SQL |

> **PySpark note:** The ETL pipeline mirrors PySpark's API intentionally. Upgrading to Spark for production scale requires replacing `pd.read_csv()` with `spark.read.csv()` and `df.groupby()` with Spark equivalents — the transformation logic stays identical.

---

## Author

**Tejas Prashant Bhanushali**  
MS in Data Science, Analytics & Engineering — Arizona State University (GPA 3.80)

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0077B5?style=flat-square&logo=linkedin)](https://linkedin.com/in/tejas-b-6a28aa263/)
[![GitHub](https://img.shields.io/badge/GitHub-Tejasb11802-181717?style=flat-square&logo=github)](https://github.com/Tejasb11802)

---

<div align="center">
<sub>Built to demonstrate end-to-end data analytics engineering across supply chain, financial, and operations domains.</sub>
</div>
