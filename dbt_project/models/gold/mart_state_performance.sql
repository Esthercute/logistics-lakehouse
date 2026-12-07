-- Gold mart: delivery performance by customer state
select
    customer_state,
    count(*)                                                       as orders,
    avg(case when is_late then 1.0 else 0.0 end)                   as late_rate,
    avg(lead_time_days)                                            as avg_lead_time_days,
    avg(case when is_late then delay_days end)                     as avg_delay_days_when_late,
    avg(freight_ratio)                                             as avg_freight_ratio
from {{ ref('fct_orders_delivery') }}
where customer_state is not null
group by customer_state
order by late_rate desc
