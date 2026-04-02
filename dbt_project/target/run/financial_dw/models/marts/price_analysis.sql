
  
    

  create  table "financial_dw"."gold_gold"."price_analysis__dbt_tmp"
  
  
    as
  
  (
    with base as (
    select * from "financial_dw"."gold_silver"."stg_stocks"
)
select
    symbol,
    company_name,
    sector,
    current_price,
    high_price,
    low_price,
    price_range,
    volume,
    pct_change,
    market_cap,
    pe_ratio,
    case
        when market_cap >= 1000000000000 then 'mega cap'
        when market_cap >= 200000000000  then 'large cap'
        when market_cap >= 10000000000   then 'mid cap'
        else 'small cap'
    end                                          as market_cap_tier,
    case
        when volume > 50000000 then 'very high volume'
        when volume > 20000000 then 'high volume'
        when volume > 5000000  then 'normal volume'
        else 'low volume'
    end                                          as volume_category,
    extracted_at
from base
order by market_cap desc
  );
  