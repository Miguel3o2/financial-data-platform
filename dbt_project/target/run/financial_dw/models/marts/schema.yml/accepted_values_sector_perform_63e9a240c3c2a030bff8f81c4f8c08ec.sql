
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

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



  
  
      
    ) dbt_internal_test