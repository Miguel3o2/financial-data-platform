
  
    

  create  table "financial_dw"."gold_gold"."sector_performance__dbt_tmp"
  
  
    as
  
  (
    with base as (
    select * from "financial_dw"."gold_silver"."stg_stocks"
)
select
    sector,
    count(*)                                     as stock_count,
    round(avg(pct_change)::numeric, 4)           as avg_pct_change,
    round(sum(market_cap)::numeric, 0)           as total_market_cap,
    round(avg(pe_ratio)::numeric, 2)             as avg_pe_ratio,
    sum(volume)                                  as total_volume,
    max(pct_change)                              as best_performer_pct,
    min(pct_change)                              as worst_performer_pct,
    case
        when avg(pct_change) >  1 then 'bullish'
        when avg(pct_change) < -1 then 'bearish'
        else 'neutral'
    end                                          as sector_sentiment
from base
group by sector
order by avg_pct_change desc
  );
  