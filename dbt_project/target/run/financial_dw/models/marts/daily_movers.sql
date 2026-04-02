
  
    

  create  table "financial_dw"."gold_gold"."daily_movers__dbt_tmp"
  
  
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
    open_price,
    price_change,
    pct_change,
    volume,
    case
        when pct_change >  2 then 'strong gainer'
        when pct_change >  0 then 'gainer'
        when pct_change < -2 then 'strong loser'
        when pct_change <  0 then 'loser'
        else 'flat'
    end                                          as movement_category,
    rank() over (order by pct_change desc)       as gain_rank,
    rank() over (order by pct_change asc)        as loss_rank,
    extracted_at
from base
order by pct_change desc
  );
  