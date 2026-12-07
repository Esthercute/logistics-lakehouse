{{ config(severity='warn') }}
-- Data quality: delivery cannot happen before purchase
select order_id, lead_time_days
from {{ ref('fct_orders_delivery') }}
where lead_time_days < 0
