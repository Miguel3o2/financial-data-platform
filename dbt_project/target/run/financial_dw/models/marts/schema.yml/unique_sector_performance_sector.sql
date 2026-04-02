
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

select
    sector as unique_field,
    count(*) as n_records

from "financial_dw"."gold_gold"."sector_performance"
where sector is not null
group by sector
having count(*) > 1



  
  
      
    ) dbt_internal_test