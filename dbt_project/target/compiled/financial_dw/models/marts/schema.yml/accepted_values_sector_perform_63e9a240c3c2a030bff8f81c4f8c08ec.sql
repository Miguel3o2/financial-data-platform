
    
    

with all_values as (

    select
        sector_sentiment as value_field,
        count(*) as n_records

    from "financial_dw"."gold_gold"."sector_performance"
    group by sector_sentiment

)

select *
from all_values
where value_field not in (
    'bullish','bearish','neutral'
)


