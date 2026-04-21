-- =============================================================================
-- DAXWELL SUPPLY CHAIN ANALYTICS - SQL KPI QUERIES
-- =============================================================================
-- These queries demonstrate SQL proficiency for computing business KPIs.
-- Written for portability (ANSI SQL); compatible with PostgreSQL, Snowflake,
-- Spark SQL, and BigQuery with minimal changes.
--
-- Author: Tejas Prashant Bhanushali
-- =============================================================================


-- ─────────────────────────────────────────────────────────────────────────────
-- 1. REVENUE BY CHANNEL WITH YEAR-OVER-YEAR GROWTH
-- Business question: How is each sales channel performing vs last year?
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    channel,
    EXTRACT(YEAR FROM order_date) AS order_year,
    EXTRACT(MONTH FROM order_date) AS order_month,
    SUM(total_revenue_usd) AS monthly_revenue,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(quantity_cases) AS total_units,
    ROUND(AVG(total_revenue_usd), 2) AS avg_order_value,
    LAG(SUM(total_revenue_usd)) OVER (
        PARTITION BY channel, EXTRACT(MONTH FROM order_date)
        ORDER BY EXTRACT(YEAR FROM order_date)
    ) AS prior_year_revenue,
    ROUND(
        (SUM(total_revenue_usd) - LAG(SUM(total_revenue_usd)) OVER (
            PARTITION BY channel, EXTRACT(MONTH FROM order_date)
            ORDER BY EXTRACT(YEAR FROM order_date)
        )) / NULLIF(LAG(SUM(total_revenue_usd)) OVER (
            PARTITION BY channel, EXTRACT(MONTH FROM order_date)
            ORDER BY EXTRACT(YEAR FROM order_date)
        ), 0) * 100, 2
    ) AS yoy_growth_pct
FROM sales_orders
GROUP BY channel, EXTRACT(YEAR FROM order_date), EXTRACT(MONTH FROM order_date)
ORDER BY channel, order_year, order_month;


-- ─────────────────────────────────────────────────────────────────────────────
-- 2. TOP 10 PRODUCTS BY GROSS PROFIT
-- Business question: Which SKUs generate the most profit?
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    s.sku,
    p.product_name,
    p.category,
    SUM(s.total_revenue_usd) AS total_revenue,
    SUM(s.quantity_cases * p.unit_cost_usd) AS total_cost,
    SUM(s.total_revenue_usd) - SUM(s.quantity_cases * p.unit_cost_usd) AS gross_profit,
    ROUND(
        (SUM(s.total_revenue_usd) - SUM(s.quantity_cases * p.unit_cost_usd))
        / NULLIF(SUM(s.total_revenue_usd), 0) * 100, 2
    ) AS gross_margin_pct,
    COUNT(DISTINCT s.order_id) AS order_count
FROM sales_orders s
JOIN products p ON s.sku = p.sku
GROUP BY s.sku, p.product_name, p.category
ORDER BY gross_profit DESC
LIMIT 10;


-- ─────────────────────────────────────────────────────────────────────────────
-- 3. SUPPLIER PERFORMANCE SCORECARD
-- Business question: Which suppliers are most reliable?
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    po.supplier_id,
    sup.supplier_name,
    sup.country,
    COUNT(*) AS total_deliveries,
    ROUND(AVG(
        EXTRACT(DAY FROM (po.actual_delivery_date - po.order_date))
    ), 1) AS avg_lead_time_days,
    ROUND(STDDEV(
        EXTRACT(DAY FROM (po.actual_delivery_date - po.order_date))
    ), 1) AS lead_time_variability,
    SUM(CASE
        WHEN po.actual_delivery_date <= po.expected_delivery_date THEN 1
        ELSE 0
    END) AS on_time_count,
    ROUND(
        SUM(CASE WHEN po.actual_delivery_date <= po.expected_delivery_date THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*), 2
    ) AS on_time_delivery_pct,
    SUM(po.total_cost_usd) AS total_spend
FROM purchase_orders po
JOIN suppliers sup ON po.supplier_id = sup.supplier_id
WHERE po.status = 'Delivered'
GROUP BY po.supplier_id, sup.supplier_name, sup.country
ORDER BY on_time_delivery_pct DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 4. INVENTORY HEALTH DASHBOARD QUERY
-- Business question: Which products need immediate reorder?
-- ─────────────────────────────────────────────────────────────────────────────
WITH latest_inventory AS (
    SELECT *
    FROM inventory
    WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM inventory)
),
avg_weekly_demand AS (
    SELECT
        sku,
        ROUND(AVG(weekly_units), 1) AS avg_weekly_units
    FROM (
        SELECT
            sku,
            DATE_TRUNC('week', order_date) AS week_start,
            SUM(quantity_cases) AS weekly_units
        FROM sales_orders
        WHERE order_date >= CURRENT_DATE - INTERVAL '90 days'
        GROUP BY sku, DATE_TRUNC('week', order_date)
    ) weekly
    GROUP BY sku
)
SELECT
    inv.sku,
    p.product_name,
    p.category,
    inv.on_hand_cases,
    inv.safety_stock_level,
    inv.reorder_point,
    COALESCE(dem.avg_weekly_units, 0) AS avg_weekly_demand,
    CASE
        WHEN COALESCE(dem.avg_weekly_units, 0) = 0 THEN 999
        ELSE ROUND(inv.on_hand_cases / dem.avg_weekly_units, 1)
    END AS weeks_of_supply,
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


-- ─────────────────────────────────────────────────────────────────────────────
-- 5. CONTRACT COMPLIANCE ANALYSIS
-- Business question: Are we honoring contracted prices?
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    c.contract_id,
    c.customer_id,
    cust.customer_name,
    c.sku,
    p.product_name,
    c.contracted_price_usd,
    s.unit_price_usd AS actual_price,
    ROUND(
        (s.unit_price_usd - c.contracted_price_usd) / c.contracted_price_usd * 100, 2
    ) AS price_variance_pct,
    CASE
        WHEN ABS(s.unit_price_usd - c.contracted_price_usd) / c.contracted_price_usd <= 0.05
        THEN 'COMPLIANT'
        ELSE 'NON-COMPLIANT'
    END AS compliance_status,
    COUNT(s.order_id) AS affected_orders,
    SUM(s.total_revenue_usd) AS affected_revenue
FROM contracts c
JOIN sales_orders s
    ON c.customer_id = s.customer_id
    AND c.sku = s.sku
    AND s.order_date BETWEEN c.contract_start AND c.contract_end
JOIN customers cust ON c.customer_id = cust.customer_id
JOIN products p ON c.sku = p.sku
WHERE c.status = 'Active'
GROUP BY c.contract_id, c.customer_id, cust.customer_name, c.sku,
         p.product_name, c.contracted_price_usd, s.unit_price_usd
HAVING ABS(s.unit_price_usd - c.contracted_price_usd) / c.contracted_price_usd > 0.05
ORDER BY price_variance_pct DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 6. CUSTOMER LIFETIME VALUE (SIMPLIFIED)
-- Business question: Who are our most valuable institutional customers?
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    s.customer_id,
    cust.customer_name,
    cust.industry,
    cust.channel,
    COUNT(DISTINCT s.order_id) AS total_orders,
    SUM(s.total_revenue_usd) AS lifetime_revenue,
    SUM(s.quantity_cases) AS lifetime_units,
    ROUND(AVG(s.total_revenue_usd), 2) AS avg_order_value,
    MIN(s.order_date) AS first_order_date,
    MAX(s.order_date) AS last_order_date,
    EXTRACT(DAY FROM (MAX(s.order_date) - MIN(s.order_date))) AS customer_tenure_days,
    COUNT(DISTINCT EXTRACT(MONTH FROM s.order_date) || '-' || EXTRACT(YEAR FROM s.order_date))
        AS active_months
FROM sales_orders s
JOIN customers cust ON s.customer_id = cust.customer_id
WHERE cust.channel = 'Institutional'
GROUP BY s.customer_id, cust.customer_name, cust.industry, cust.channel
ORDER BY lifetime_revenue DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 7. SEASONALITY ANALYSIS (MONTHLY REVENUE INDEX)
-- Business question: What months drive peak demand?
-- ─────────────────────────────────────────────────────────────────────────────
WITH monthly_totals AS (
    SELECT
        EXTRACT(MONTH FROM order_date) AS month_num,
        SUM(total_revenue_usd) AS total_revenue
    FROM sales_orders
    GROUP BY EXTRACT(MONTH FROM order_date)
),
overall_avg AS (
    SELECT AVG(total_revenue) AS avg_monthly_revenue
    FROM monthly_totals
)
SELECT
    mt.month_num,
    CASE mt.month_num
        WHEN 1 THEN 'January'   WHEN 2 THEN 'February'  WHEN 3 THEN 'March'
        WHEN 4 THEN 'April'     WHEN 5 THEN 'May'       WHEN 6 THEN 'June'
        WHEN 7 THEN 'July'      WHEN 8 THEN 'August'    WHEN 9 THEN 'September'
        WHEN 10 THEN 'October'  WHEN 11 THEN 'November' WHEN 12 THEN 'December'
    END AS month_name,
    ROUND(mt.total_revenue, 2) AS total_revenue,
    ROUND(oa.avg_monthly_revenue, 2) AS avg_monthly_revenue,
    ROUND(mt.total_revenue / oa.avg_monthly_revenue * 100, 1) AS seasonality_index
FROM monthly_totals mt
CROSS JOIN overall_avg oa
ORDER BY mt.month_num;


-- ─────────────────────────────────────────────────────────────────────────────
-- 8. GEOGRAPHIC REVENUE CONCENTRATION
-- Business question: Where are our customers?
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    ship_to_state,
    channel,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(total_revenue_usd) AS total_revenue,
    ROUND(
        SUM(total_revenue_usd) * 100.0 / SUM(SUM(total_revenue_usd)) OVER (), 2
    ) AS revenue_share_pct,
    ROUND(AVG(total_revenue_usd), 2) AS avg_order_value
FROM sales_orders
WHERE ship_to_state IS NOT NULL
GROUP BY ship_to_state, channel
ORDER BY total_revenue DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 9. PURCHASE ORDER SPEND TREND (MONTHLY)
-- Business question: How much are we spending on inbound supply?
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    EXTRACT(YEAR FROM order_date) AS year,
    EXTRACT(MONTH FROM order_date) AS month,
    supplier_id,
    shipping_method,
    COUNT(*) AS po_count,
    SUM(quantity_cases) AS total_cases,
    SUM(total_cost_usd) AS total_spend,
    ROUND(AVG(total_cost_usd), 2) AS avg_po_value
FROM purchase_orders
WHERE status != 'Cancelled'
GROUP BY EXTRACT(YEAR FROM order_date), EXTRACT(MONTH FROM order_date),
         supplier_id, shipping_method
ORDER BY year, month, supplier_id;


-- ─────────────────────────────────────────────────────────────────────────────
-- 10. DAILY SALES ANOMALY DETECTION (Z-SCORE)
-- Business question: Were there any unusual days that need investigation?
-- ─────────────────────────────────────────────────────────────────────────────
WITH daily_stats AS (
    SELECT
        order_date,
        SUM(total_revenue_usd) AS daily_revenue,
        COUNT(DISTINCT order_id) AS daily_orders
    FROM sales_orders
    GROUP BY order_date
),
rolling_stats AS (
    SELECT
        order_date,
        daily_revenue,
        daily_orders,
        AVG(daily_revenue) OVER (
            ORDER BY order_date ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS rolling_mean,
        STDDEV(daily_revenue) OVER (
            ORDER BY order_date ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS rolling_std
    FROM daily_stats
)
SELECT
    order_date,
    daily_revenue,
    ROUND(rolling_mean, 2) AS rolling_30d_mean,
    ROUND((daily_revenue - rolling_mean) / NULLIF(rolling_std, 0), 2) AS z_score,
    CASE
        WHEN (daily_revenue - rolling_mean) / NULLIF(rolling_std, 0) > 2.5 THEN 'SPIKE'
        WHEN (daily_revenue - rolling_mean) / NULLIF(rolling_std, 0) < -2.5 THEN 'DROP'
        ELSE 'NORMAL'
    END AS anomaly_flag
FROM rolling_stats
WHERE ABS((daily_revenue - rolling_mean) / NULLIF(rolling_std, 0)) > 2.5
ORDER BY order_date;
