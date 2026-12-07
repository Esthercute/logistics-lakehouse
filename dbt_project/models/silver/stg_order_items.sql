-- Silver: typed order items with a surrogate key
select
    order_id || '-' || order_item_id                       as order_item_key,
    order_id,
    try_cast(order_item_id as integer)                     as order_item_id,
    product_id,
    seller_id,
    try_cast(shipping_limit_date as timestamp)             as shipping_limit_at,
    try_cast(price as double)                              as price,
    try_cast(freight_value as double)                      as freight_value
from read_parquet('data/bronze/order_items.parquet')
qualify row_number() over (partition by order_id, order_item_id order by _ingested_at desc) = 1
