# Data Dictionary

## Source Datasets

- fund_master: Scheme master with AMFI codes, fund house, category, risk, launch date, and fees.
- nav_history: Daily NAV history expanded to a full calendar date range and forward-filled across weekends and holidays.
- aum_by_fund_house: Quarterly AUM snapshots by fund house with AUM units in lakh crore and crore.
- monthly_sip_inflows: Monthly SIP inflow trend with active accounts, new accounts, SIP AUM, and YoY growth.
- category_inflows: Monthly category-level net inflows across equity, debt, hybrid, and thematic buckets.
- industry_folio_count: Monthly folio counts across total, equity, debt, hybrid, and other folios.
- scheme_performance: Scheme-level performance metrics including returns, beta, Sharpe ratio, drawdown, and expense ratio.
- investor_transactions: Investor transaction records with transaction type, amount, geography, age, gender, income, and KYC status.
- portfolio_holdings: Latest portfolio holdings with sector weights and market values by scheme.
- benchmark_indices: Daily benchmark index close values used for comparative analysis.

## Star Schema Tables

- dim_fund: one row per scheme, keyed by amfi_code.
- dim_date: one row per calendar date, keyed by date_key.
- fact_nav: daily NAV observations keyed by (amfi_code, date_key).
- fact_transactions: investor transactions keyed by transaction_row_id.
- fact_performance: one row per scheme with return and risk metrics keyed by amfi_code.
- fact_aum: AUM snapshots keyed by (date_key, fund_house).