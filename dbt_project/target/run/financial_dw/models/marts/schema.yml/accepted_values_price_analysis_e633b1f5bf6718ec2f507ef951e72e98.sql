
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

with all_values as (

    select
        market_cap_tier as value_field,
        count(*) as n_records

    from "financial_dw"."gold_gold"."price_analysis"
    group by market_cap_tier

)

select *
from all_values
where value_field not in (
    'mega cap','large cap','mid cap','small cap'
)



  
  
      
    ) dbt_internal_test