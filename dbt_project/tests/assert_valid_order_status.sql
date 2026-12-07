{{ config(severity='warn') }}
-- Data quality: unexpected order statuses
select order_id, order_status
from {{ ref('stg_orders') }}
where order_status not in
    ('created', 'approved', 'invoiced', 'processing', 'shipped', 'delivered', 'unavailable', 'canceled')
