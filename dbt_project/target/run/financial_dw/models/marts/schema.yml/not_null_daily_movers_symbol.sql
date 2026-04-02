
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select symbol
from "financial_dw"."gold_gold"."daily_movers"
where symbol is null



  
  
      
    ) dbt_internal_test