
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select pct_change
from "financial_dw"."gold_gold"."daily_movers"
where pct_change is null



  
  
      
    ) dbt_internal_test