-- Silver: sellers
select
    seller_id,
    seller_zip_code_prefix                                 as zip_prefix,
    lower(trim(seller_city))                               as city,
    upper(trim(seller_state))                              as seller_state
from read_parquet('data/bronze/sellers.parquet')
qualify row_number() over (partition by seller_id order by _ingested_at desc) = 1
