
  create view "financial_dw"."gold_silver"."stg_stocks__dbt_tmp"
    
    
  as (
    select
    symbol,
    company_name,
    sector,
    industry,
    current_price,
    open_price,
    high_price,
    low_price,
    volume,
    market_cap,
    pe_ratio,
    price_change,
    pct_change,
    price_range,
    extracted_at::timestamp as extracted_at
from silver.stocks
  );