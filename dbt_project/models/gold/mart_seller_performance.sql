-- Gold mart: seller scorecard (orders that contain at least one item from the seller)
with seller_orders as (
    select
        seller_id,
        order_id,
        sum(price)          as seller_revenue,
        sum(freight_value)  as seller_freight
    from {{ ref('stg_order_items') }}
    group by seller_id, order_id
)

select
    s.seller_id,
    s.seller_state,
    count(*)                                                       as orders,
    avg(case when f.is_late then 1.0 else 0.0 end)                 as late_rate,
    avg(f.lead_time_days)                                          as avg_lead_time_days,
    sum(so.seller_revenue)                                         as revenue,
    sum(so.seller_freight)                                         as freight
from seller_orders so
join {{ ref('fct_orders_delivery') }} f on f.order_id = so.order_id
join {{ ref('stg_sellers') }} s on s.seller_id = so.seller_id
group by s.seller_id, s.seller_state
