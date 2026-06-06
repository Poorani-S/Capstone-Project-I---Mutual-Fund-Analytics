-- Query 1: Top 5 funds by AUM
SELECT
    f.amfi_code,
    f.scheme_name,
    p.aum_crore,
    p.expense_ratio_pct,
    p.risk_grade
FROM fact_performance AS p
JOIN dim_fund AS f
    ON f.amfi_code = p.amfi_code
ORDER BY p.aum_crore DESC
LIMIT 5;

-- Query 2: Average NAV per month
SELECT
    substr(n.date_key, 1, 7) AS month,
    ROUND(AVG(n.nav), 4) AS avg_nav
FROM fact_nav AS n
GROUP BY substr(n.date_key, 1, 7)
ORDER BY month;

-- Query 3: SIP YoY growth
WITH sip_series AS (
    SELECT
        month,
        sip_inflow_crore,
        LAG(sip_inflow_crore, 12) OVER (ORDER BY month) AS sip_inflow_prev_year
    FROM monthly_sip_inflows
)
SELECT
    month,
    sip_inflow_crore,
    sip_inflow_prev_year,
    CASE
        WHEN sip_inflow_prev_year IS NULL THEN NULL
        ELSE ROUND(((sip_inflow_crore - sip_inflow_prev_year) * 100.0) / sip_inflow_prev_year, 2)
    END AS yoy_growth_pct
FROM sip_series
ORDER BY month;

-- Query 4: Transactions by state
SELECT
    state,
    COUNT(*) AS transaction_count,
    ROUND(SUM(amount_inr), 2) AS total_amount_inr
FROM investor_transactions
GROUP BY state
ORDER BY total_amount_inr DESC;

-- Query 5: Funds with expense ratio above 1%
SELECT
    amfi_code,
    scheme_name,
    fund_house,
    expense_ratio_pct,
    risk_category
FROM dim_fund
WHERE expense_ratio_pct > 1.0
ORDER BY expense_ratio_pct DESC, scheme_name;

-- Query 6: Latest AUM by fund house
WITH latest_aum AS (
    SELECT
        fund_house,
        date_key,
        aum_lakh_crore,
        aum_crore,
        ROW_NUMBER() OVER (PARTITION BY fund_house ORDER BY date_key DESC) AS rn
    FROM fact_aum
)
SELECT
    fund_house,
    aum_lakh_crore,
    aum_crore
FROM latest_aum
WHERE rn = 1
ORDER BY aum_lakh_crore DESC;

-- Query 7: Top 5 schemes by 5-year return
SELECT
    amfi_code,
    scheme_name,
    return_5yr_pct,
    sharpe_ratio,
    beta
FROM fact_performance
ORDER BY return_5yr_pct DESC
LIMIT 5;

-- Query 8: Investor transaction mix by city tier
SELECT
    city_tier,
    transaction_type,
    COUNT(*) AS transaction_count,
    ROUND(SUM(amount_inr), 2) AS total_amount_inr
FROM fact_transactions
GROUP BY city_tier, transaction_type
ORDER BY city_tier, total_amount_inr DESC;

-- Query 9: Sector allocation from portfolio holdings
SELECT
    sector,
    ROUND(SUM(weight_pct), 2) AS total_weight_pct,
    ROUND(SUM(market_value_cr), 2) AS total_market_value_cr
FROM portfolio_holdings
GROUP BY sector
ORDER BY total_weight_pct DESC;

-- Query 10: Forward-filled NAV coverage by scheme
SELECT
    f.scheme_name,
    COUNT(*) AS nav_rows,
    SUM(CASE WHEN n.is_forward_filled = 1 THEN 1 ELSE 0 END) AS forward_filled_rows
FROM fact_nav AS n
JOIN dim_fund AS f
    ON f.amfi_code = n.amfi_code
GROUP BY f.scheme_name
ORDER BY forward_filled_rows DESC, nav_rows DESC;
