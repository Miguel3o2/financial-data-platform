
    
    

with all_values as (

    select
        volume_category as value_field,
        count(*) as n_records

    from "financial_dw"."gold_gold"."price_analysis"
    group by volume_category

)

select *
from all_values
where value_field not in (
    'very high volume','high volume','normal volume','low volume'
)


