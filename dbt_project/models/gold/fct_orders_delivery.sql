-- Gold fact: one row per delivered order with delivery performance metrics
with items as (
    select
        order_id,
        count(*)            as item_count,
        sum(price)          as items_value,
        sum(freight_value)  as freight_value
    from {{ ref('stg_order_items') }}
    group by order_id
)

select
    o.order_id,
    o.customer_id,
    c.state                                                        as customer_state,
    o.purchased_at,
    date_trunc('month', o.purchased_at)                            as purchase_month,
    o.delivered_at,
    o.estimated_delivery_at,
    date_diff('day', o.purchased_at, o.delivered_at)               as lead_time_days,
    date_diff('day', o.purchased_at, o.estimated_delivery_at)      as promised_days,
    date_diff('day', o.estimated_delivery_at, o.delivered_at)      as delay_days,
    o.delivered_at > o.estimated_delivery_at                       as is_late,
    i.item_count,
    i.items_value,
    i.freight_value,
    i.freight_value / nullif(i.items_value, 0)                     as freight_ratio
from {{ ref('stg_orders') }} o
left join {{ ref('stg_customers') }} c on c.customer_id = o.customer_id
left join items i on i.order_id = o.order_id
where o.order_status = 'delivered'
  and o.purchased_at is not null
  and o.delivered_at is not null
