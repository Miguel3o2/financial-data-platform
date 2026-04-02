
    
    

select
    sector as unique_field,
    count(*) as n_records

from "financial_dw"."gold_gold"."sector_performance"
where sector is not null
group by sector
having count(*) > 1


