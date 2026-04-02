
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select sector
from "financial_dw"."gold_gold"."sector_performance"
where sector is null



  
  
      
    ) dbt_internal_test