
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

with all_values as (

    select
        movement_category as value_field,
        count(*) as n_records

    from "financial_dw"."gold_gold"."daily_movers"
    group by movement_category

)

select *
from all_values
where value_field not in (
    'strong gainer','gainer','flat','loser','strong loser'
)



  
  
      
    ) dbt_internal_test