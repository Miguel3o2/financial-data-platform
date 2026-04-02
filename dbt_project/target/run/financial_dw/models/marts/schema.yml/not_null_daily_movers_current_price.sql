
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select current_price
from "financial_dw"."gold_gold"."daily_movers"
where current_price is null



  
  
      
    ) dbt_internal_test