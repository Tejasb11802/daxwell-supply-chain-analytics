"""
=============================================================================
DAXWELL SUPPLY CHAIN ANALYTICS - INTERACTIVE DASHBOARD
=============================================================================
Streamlit dashboard providing real-time visibility into:
    - Revenue performance by channel and category
    - Supplier reliability scorecard
    - Inventory health monitoring
    - Demand forecasts
    - Anomaly alerts

Run with: streamlit run dashboard/app.py

Author: Tejas Prashant Bhanushali
=============================================================================
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
import os

# ── Configuration ────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
AGG_DIR = os.path.join(BASE_DIR, "data", "aggregated")
KPI_DIR = os.path.join(BASE_DIR, "data", "kpis")
FORECAST_DIR = os.path.join(BASE_DIR, "data", "forecasts")
ANOMALY_DIR = os.path.join(BASE_DIR, "data", "anomalies")

st.set_page_config(
    page_title="Daxwell Supply Chain Analytics",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .stMetric > div {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)


# ── Data Loading ─────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    """Load all processed data files."""
    data = {}

    # Aggregated tables
    agg_files = {
        "monthly_channel": "monthly_revenue_by_channel.csv",
        "monthly_category": "monthly_revenue_by_category.csv",
        "supplier_perf": "supplier_performance.csv",
        "product_perf": "product_performance.csv",
        "geo_sales": "geographic_sales.csv",
        "daily_sales": "daily_sales_timeseries.csv",
        "latest_inventory": "latest_inventory_health.csv",
    }
    for key, fname in agg_files.items():
        path = os.path.join(AGG_DIR, fname)
        if os.path.exists(path):
            data[key] = pd.read_csv(path)

    # KPIs
    kpi_path = os.path.join(KPI_DIR, "all_kpis.json")
    if os.path.exists(kpi_path):
        with open(kpi_path) as f:
            data["kpis"] = json.load(f)

    # Forecasts
    for fname in ["daily_revenue_forecast.csv", "revenue_actual_vs_forecast.csv",
                   "category_demand_forecast.csv", "channel_revenue_forecast.csv"]:
        path = os.path.join(FORECAST_DIR, fname)
        if os.path.exists(path):
            data[fname.replace(".csv", "")] = pd.read_csv(path)

    # Anomalies
    for fname in ["sales_anomalies.csv", "supplier_anomalies.csv",
                   "inventory_risk_assessment.csv"]:
        path = os.path.join(ANOMALY_DIR, fname)
        if os.path.exists(path):
            data[fname.replace(".csv", "")] = pd.read_csv(path)

    # Alert summary
    alert_path = os.path.join(ANOMALY_DIR, "alert_summary.json")
    if os.path.exists(alert_path):
        with open(alert_path) as f:
            data["alerts"] = json.load(f)

    return data


data = load_data()

# ── Sidebar ──────────────────────────────────────────────────────────────────
st.sidebar.title("📦 Daxwell Analytics")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Navigate",
    ["📊 Executive Summary", "💰 Revenue Analytics", "🚚 Supply Chain",
     "📦 Inventory Health", "🔮 Demand Forecast", "⚠️ Anomaly Alerts"]
)
st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Built by:** Tejas P. Bhanushali\n\n"
    "**Stack:** Python | PySpark | SQL | Streamlit\n\n"
    "**Data:** Synthetic (modeled after Daxwell operations)"
)


# =============================================================================
# PAGE 1: EXECUTIVE SUMMARY
# =============================================================================
if page == "📊 Executive Summary":
    st.title("📊 Executive Summary Dashboard")
    st.markdown("Real-time overview of Daxwell's supply chain and financial performance.")

    kpis = data.get("kpis", {})
    fin = kpis.get("financial", {})
    sc = kpis.get("supply_chain", {})
    ops = kpis.get("operations", {})

    # ── Top-level KPI Cards ──
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Revenue", f"${fin.get('total_revenue', 0):,.0f}")
    col2.metric("Gross Margin", f"{fin.get('overall_gross_margin_pct', 0)}%")
    col3.metric("On-Time Delivery", f"{sc.get('on_time_delivery_rate', 0)}%")
    col4.metric("Stockout Rate", f"{ops.get('current_stockout_rate', 0)}%")

    col5, col6, col7, col8 = st.columns(4)
    col5.metric("Avg Lead Time", f"{sc.get('avg_lead_time_days', 0)} days")
    col6.metric("Orders/Day", f"{ops.get('orders_per_day', 0)}")
    col7.metric("Overdue Revenue", f"${fin.get('overdue_revenue', 0):,.0f}")
    col8.metric("Inventory Turns", f"{ops.get('inventory_turnover', 0)}x")

    st.markdown("---")

    # ── Revenue Trend ──
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Monthly Revenue Trend by Channel")
        if "monthly_channel" in data:
            mc = data["monthly_channel"]
            mc["date"] = pd.to_datetime(
                mc["order_year"].astype(str) + "-" +
                mc["order_month"].astype(str).str.zfill(2) + "-01"
            )
            fig = px.area(
                mc, x="date", y="total_revenue", color="channel",
                labels={"total_revenue": "Revenue ($)", "date": "Month"},
                color_discrete_map={"Amazon": "#FF9900", "Institutional": "#2E86AB",
                                    "DTC": "#A23B72"}
            )
            fig.update_layout(height=400, margin=dict(l=20, r=20, t=30, b=20))
            st.plotly_chart(fig, use_container_width=True)

    with col_right:
        st.subheader("Revenue by Product Category")
        if "monthly_category" in data:
            cat_total = data["monthly_category"].groupby("category")["total_revenue"].sum().reset_index()
            fig = px.pie(
                cat_total, values="total_revenue", names="category",
                color_discrete_sequence=px.colors.qualitative.Set2,
                hole=0.4
            )
            fig.update_layout(height=400, margin=dict(l=20, r=20, t=30, b=20))
            st.plotly_chart(fig, use_container_width=True)

    # ── Alerts Banner ──
    alerts = data.get("alerts", {})
    if alerts.get("critical_alerts", 0) > 0:
        st.error(
            f"🚨 **{alerts['critical_alerts']} critical alerts** detected across "
            f"{alerts['total_alerts']} total anomalies. Check the Anomaly Alerts page."
        )


# =============================================================================
# PAGE 2: REVENUE ANALYTICS
# =============================================================================
elif page == "💰 Revenue Analytics":
    st.title("💰 Revenue Analytics")

    tab1, tab2, tab3 = st.tabs(["Channel Performance", "Product Performance", "Geographic"])

    with tab1:
        if "monthly_channel" in data:
            mc = data["monthly_channel"]
            mc["date"] = pd.to_datetime(
                mc["order_year"].astype(str) + "-" +
                mc["order_month"].astype(str).str.zfill(2) + "-01"
            )

            # Revenue by channel over time
            fig = px.bar(
                mc, x="date", y="total_revenue", color="channel",
                barmode="group",
                labels={"total_revenue": "Revenue ($)", "date": "Month"},
                color_discrete_map={"Amazon": "#FF9900", "Institutional": "#2E86AB",
                                    "DTC": "#A23B72"}
            )
            fig.update_layout(height=450)
            st.plotly_chart(fig, use_container_width=True)

            # Margin comparison
            st.subheader("Gross Margin by Channel")
            margin_by_channel = mc.groupby("channel").agg(
                total_rev=("total_revenue", "sum"),
                total_profit=("gross_profit", "sum")
            ).reset_index()
            margin_by_channel["margin_pct"] = round(
                margin_by_channel["total_profit"] / margin_by_channel["total_rev"] * 100, 2
            )
            fig = px.bar(
                margin_by_channel, x="channel", y="margin_pct",
                color="channel", text="margin_pct",
                labels={"margin_pct": "Gross Margin %"},
                color_discrete_map={"Amazon": "#FF9900", "Institutional": "#2E86AB",
                                    "DTC": "#A23B72"}
            )
            fig.update_layout(height=350, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    with tab2:
        if "product_perf" in data:
            pp = data["product_perf"]
            st.subheader("Top 15 Products by Revenue")
            top15 = pp.head(15)
            fig = px.bar(
                top15, x="total_revenue", y="product_name", orientation="h",
                color="category", text="total_revenue",
                labels={"total_revenue": "Revenue ($)", "product_name": "Product"},
            )
            fig.update_layout(height=500, yaxis=dict(autorange="reversed"))
            fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
            st.plotly_chart(fig, use_container_width=True)

            st.subheader("All Products Performance")
            st.dataframe(
                pp[["sku", "product_name", "category", "total_revenue", "total_profit",
                    "total_units", "avg_margin_pct"]].style.format({
                    "total_revenue": "${:,.2f}",
                    "total_profit": "${:,.2f}",
                    "avg_margin_pct": "{:.1f}%"
                }),
                use_container_width=True, height=400
            )

    with tab3:
        if "geo_sales" in data:
            geo = data["geo_sales"]
            state_rev = geo.groupby("ship_to_state")["total_revenue"].sum().reset_index()
            st.subheader("Revenue by State")
            fig = px.bar(
                state_rev.sort_values("total_revenue", ascending=False),
                x="ship_to_state", y="total_revenue",
                labels={"total_revenue": "Revenue ($)", "ship_to_state": "State"},
                color="total_revenue", color_continuous_scale="Viridis"
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)


# =============================================================================
# PAGE 3: SUPPLY CHAIN
# =============================================================================
elif page == "🚚 Supply Chain":
    st.title("🚚 Supply Chain Performance")

    if "supplier_perf" in data:
        sp = data["supplier_perf"]

        # Supplier KPI cards
        cols = st.columns(len(sp))
        for i, (_, row) in enumerate(sp.iterrows()):
            with cols[i]:
                st.metric(
                    row["supplier_name"][:20],
                    f"{row['on_time_rate']*100:.1f}% OTD",
                    f"Avg {row['avg_lead_time']:.0f} days"
                )

        st.markdown("---")

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("On-Time Delivery Rate by Supplier")
            fig = px.bar(
                sp, x="supplier_name", y="on_time_rate",
                color="country", text=sp["on_time_rate"].apply(lambda x: f"{x*100:.1f}%"),
                labels={"on_time_rate": "OTD Rate", "supplier_name": "Supplier"},
            )
            fig.update_layout(height=400, xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("Lead Time Distribution by Supplier")
            # Load raw PO data for box plot
            po_path = os.path.join(CLEAN_DIR, "purchase_orders.csv")
            if os.path.exists(po_path):
                po = pd.read_csv(po_path)
                po["order_date"] = pd.to_datetime(po["order_date"])
                po["actual_delivery_date"] = pd.to_datetime(po["actual_delivery_date"])
                delivered = po[po["status"] == "Delivered"].copy()
                delivered["lead_time"] = (
                    delivered["actual_delivery_date"] - delivered["order_date"]
                ).dt.days
                fig = px.box(
                    delivered, x="supplier_id", y="lead_time",
                    labels={"lead_time": "Lead Time (days)", "supplier_id": "Supplier"},
                    color="supplier_id"
                )
                fig.update_layout(height=400, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

        # Supplier Scorecard Table
        st.subheader("Supplier Scorecard")
        st.dataframe(
            sp[["supplier_name", "country", "specialization", "total_pos",
                "avg_lead_time", "std_lead_time", "on_time_rate", "total_spend"]].style.format({
                "avg_lead_time": "{:.1f} days",
                "std_lead_time": "{:.1f} days",
                "on_time_rate": "{:.1%}",
                "total_spend": "${:,.2f}"
            }),
            use_container_width=True
        )


# =============================================================================
# PAGE 4: INVENTORY HEALTH
# =============================================================================
elif page == "📦 Inventory Health":
    st.title("📦 Inventory Health Monitor")

    if "latest_inventory" in data:
        inv = data["latest_inventory"]

        # Health summary
        col1, col2, col3, col4 = st.columns(4)
        total_skus = len(inv)
        stockouts = (inv["is_stockout"] == True).sum()
        below_safety = (inv["is_below_safety_stock"] == True).sum()
        healthy = total_skus - stockouts - below_safety

        col1.metric("Total Active SKUs", total_skus)
        col2.metric("Healthy", healthy, delta=f"{healthy/total_skus*100:.0f}%")
        col3.metric("Below Safety Stock", below_safety,
                     delta=f"-{below_safety}", delta_color="inverse")
        col4.metric("Stockouts", stockouts, delta=f"-{stockouts}", delta_color="inverse")

        st.markdown("---")

        # Inventory Health Distribution
        col_left, col_right = st.columns(2)

        with col_left:
            if "inventory_health" in inv.columns:
                st.subheader("Inventory Health Distribution")
                health_counts = inv["inventory_health"].value_counts().reset_index()
                health_counts.columns = ["status", "count"]
                color_map = {
                    "Stockout": "#e74c3c", "Critical": "#e67e22",
                    "Low": "#f39c12", "Healthy": "#2ecc71", "Overstock": "#3498db"
                }
                fig = px.pie(
                    health_counts, values="count", names="status",
                    color="status", color_discrete_map=color_map, hole=0.4
                )
                fig.update_layout(height=350)
                st.plotly_chart(fig, use_container_width=True)

        with col_right:
            st.subheader("Stock Levels by Category")
            if "category" in inv.columns:
                cat_inv = inv.groupby("category")["on_hand_cases"].sum().reset_index()
                fig = px.bar(
                    cat_inv, x="category", y="on_hand_cases",
                    color="category",
                    labels={"on_hand_cases": "Total Cases On Hand"},
                )
                fig.update_layout(height=350, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

        # Risk Table
        if "inventory_risk_assessment" in data:
            st.subheader("⚠️ Inventory Risk Assessment")
            risk = data["inventory_risk_assessment"]
            risk_display = risk[risk["risk_level"].isin(["STOCKOUT", "CRITICAL", "HIGH"])]
            if len(risk_display) > 0:
                st.dataframe(
                    risk_display[["sku", "product_name", "category", "current_stock",
                                  "safety_stock", "weeks_of_supply", "risk_level",
                                  "recommended_action"]],
                    use_container_width=True
                )
            else:
                st.success("No high-risk inventory items at this time.")


# =============================================================================
# PAGE 5: DEMAND FORECAST
# =============================================================================
elif page == "🔮 Demand Forecast":
    st.title("🔮 Demand Forecast")

    # Revenue Forecast
    if "revenue_actual_vs_forecast" in data:
        st.subheader("Daily Revenue: Actual vs Forecast")
        rvf = data["revenue_actual_vs_forecast"]
        rvf["date"] = pd.to_datetime(rvf["date"])

        # Show only recent period
        cutoff = rvf["date"].max() - pd.Timedelta(days=180)
        recent = rvf[rvf["date"] >= cutoff]

        fig = go.Figure()
        actual = recent[recent["type"] == "actual"]
        forecast = recent[recent["type"] == "forecast"]

        fig.add_trace(go.Scatter(
            x=actual["date"], y=actual["daily_revenue"],
            mode="lines", name="Actual", line=dict(color="#2E86AB")
        ))
        fig.add_trace(go.Scatter(
            x=forecast["date"], y=forecast["daily_revenue"],
            mode="lines", name="Forecast", line=dict(color="#E74C3C", dash="dash")
        ))
        fig.update_layout(
            height=400,
            xaxis_title="Date", yaxis_title="Daily Revenue ($)",
            legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01)
        )
        st.plotly_chart(fig, use_container_width=True)

    # Channel Forecast
    if "channel_revenue_forecast" in data:
        st.subheader("Channel Revenue Forecast (Next Quarter)")
        cf = data["channel_revenue_forecast"]
        fig = px.bar(
            cf, x="date", y="forecast_revenue", color="channel",
            barmode="group",
            labels={"forecast_revenue": "Forecasted Revenue ($)", "date": "Month"},
            color_discrete_map={"Amazon": "#FF9900", "Institutional": "#2E86AB",
                                "DTC": "#A23B72"}
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    # Category Demand Forecast
    if "category_demand_forecast" in data:
        st.subheader("Category Demand Forecast (Weekly Units)")
        cdf = data["category_demand_forecast"]
        cdf["week_start"] = pd.to_datetime(cdf["week_start"])
        cutoff = cdf["week_start"].max() - pd.Timedelta(weeks=26)
        recent_cdf = cdf[cdf["week_start"] >= cutoff]

        fig = px.line(
            recent_cdf, x="week_start", y="forecast_units", color="category",
            labels={"forecast_units": "Weekly Units", "week_start": "Week"},
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)


# =============================================================================
# PAGE 6: ANOMALY ALERTS
# =============================================================================
elif page == "⚠️ Anomaly Alerts":
    st.title("⚠️ Anomaly Detection & Alerts")

    alerts = data.get("alerts", {})
    col1, col2 = st.columns(2)
    col1.metric("Total Anomalies", alerts.get("total_alerts", 0))
    col2.metric("Critical Alerts", alerts.get("critical_alerts", 0))

    st.markdown("---")

    # Sales Anomalies
    if "sales_anomalies" in data:
        st.subheader("📈 Sales Volume Anomalies")
        sa = data["sales_anomalies"]
        high = sa[sa["severity"] == "HIGH"]
        if len(high) > 0:
            st.warning(f"**{len(high)} high-severity** sales anomalies detected")
        st.dataframe(
            sa.sort_values("z_score", key=abs, ascending=False).head(20),
            use_container_width=True
        )

    # Supplier Anomalies
    if "supplier_anomalies" in data:
        st.subheader("🚚 Supplier Lead Time Anomalies")
        sup_a = data["supplier_anomalies"]
        st.dataframe(
            sup_a.sort_values("z_score", key=abs, ascending=False).head(20),
            use_container_width=True
        )

    # Inventory Risk
    if "inventory_risk_assessment" in data:
        st.subheader("📦 Inventory Risk Assessment")
        risk = data["inventory_risk_assessment"]

        risk_counts = risk["risk_level"].value_counts().reset_index()
        risk_counts.columns = ["risk_level", "count"]
        color_map = {
            "STOCKOUT": "#e74c3c", "CRITICAL": "#e67e22",
            "HIGH": "#f39c12", "MEDIUM": "#f1c40f", "LOW": "#2ecc71"
        }
        fig = px.bar(
            risk_counts, x="risk_level", y="count", color="risk_level",
            color_discrete_map=color_map,
            labels={"count": "Number of SKUs", "risk_level": "Risk Level"},
        )
        fig.update_layout(height=300, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        # Show critical items
        critical = risk[risk["risk_level"].isin(["STOCKOUT", "CRITICAL"])]
        if len(critical) > 0:
            st.error(f"**{len(critical)} SKUs** require immediate action:")
            st.dataframe(critical, use_container_width=True)
