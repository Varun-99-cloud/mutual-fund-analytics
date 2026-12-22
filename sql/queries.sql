-- 1. Top 5 funds by AUM
SELECT f.amfi_code, f.scheme_name, f.fund_house, p.aum_crore
FROM fact_performance p
JOIN dim_fund f ON f.amfi_code = p.amfi_code
ORDER BY p.aum_crore DESC
LIMIT 5;

-- 2. Average NAV per month
SELECT d.year, d.month, d.month_name, ROUND(AVG(n.nav), 2) AS avg_nav
FROM fact_nav n
JOIN dim_date d ON d.date_key = n.date_key
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;

-- 3. SIP YoY growth
SELECT
    month,
    sip_inflow_crore,
    LAG(sip_inflow_crore, 12) OVER (ORDER BY month) AS prev_year_sip_crore,
    ROUND(
        (sip_inflow_crore - LAG(sip_inflow_crore, 12) OVER (ORDER BY month)) * 100.0
        / NULLIF(LAG(sip_inflow_crore, 12) OVER (ORDER BY month), 0),
        2
    ) AS computed_yoy_growth_pct
FROM monthly_sip_inflows
ORDER BY month;

-- 4. Transactions by investor state
SELECT
    COALESCE(investor_state, 'Unknown') AS state,
    COUNT(*) AS txn_count,
    ROUND(SUM(amount), 2) AS total_amount
FROM fact_transactions
GROUP BY COALESCE(investor_state, 'Unknown')
ORDER BY total_amount DESC;

-- 5. Funds with expense ratio < 1%
SELECT amfi_code, scheme_name, fund_house, expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1.0
ORDER BY expense_ratio_pct ASC;

-- 6. Transaction mix by type
SELECT transaction_type, COUNT(*) AS txn_count, ROUND(SUM(amount), 2) AS total_amount
FROM fact_transactions
GROUP BY transaction_type
ORDER BY total_amount DESC;

-- 7. KYC verification breakdown
SELECT kyc_status, COUNT(*) AS txn_count,
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_share
FROM fact_transactions
GROUP BY kyc_status;

-- 8. Risk-adjusted leaders (Sharpe ratio)
SELECT f.scheme_name, f.category, p.return_3yr_pct, p.sharpe_ratio, p.max_drawdown_pct
FROM fact_performance p
JOIN dim_fund f ON f.amfi_code = p.amfi_code
ORDER BY p.sharpe_ratio DESC
LIMIT 10;

-- 9. Category-wise net inflows total
SELECT category, ROUND(SUM(net_inflow_crore), 2) AS total_net_inflow_crore
FROM category_inflows
GROUP BY category
ORDER BY total_net_inflow_crore DESC;

-- 10. Latest fund-house AUM snapshot
SELECT fund_house, date_key, aum_crore, num_schemes
FROM fact_aum
WHERE date_key = (SELECT MAX(date_key) FROM fact_aum)
ORDER BY aum_crore DESC;
