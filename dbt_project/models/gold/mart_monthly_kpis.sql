-- Gold mart: monthly delivery KPIs
select
    purchase_month,
    count(*)                                                       as orders,
    avg(case when is_late then 0.0 else 1.0 end)                   as on_time_rate,
    avg(lead_time_days)                                            as avg_lead_time_days,
    avg(case when is_late then delay_days end)                     as avg_delay_days_when_late,
    avg(freight_ratio)                                             as avg_freight_ratio
from {{ ref('fct_orders_delivery') }}
group by purchase_month
order by purchase_month
