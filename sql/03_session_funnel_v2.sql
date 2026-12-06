-- Step 3 (final data pull): same as 02, plus the two checkout sub-steps
-- Funnel: Session -> Product view -> Add to cart -> Begin checkout -> Shipping info -> Payment info -> Purchase
-- Strict funnel: a session only counts at a stage if it also reached every earlier stage.
-- Export as CSV (Save results -> CSV) and upload it to the chat.

WITH events AS (
  SELECT
    user_pseudo_id,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id') AS session_id,
    event_name,
    device.category AS device,
    geo.country AS country,
    traffic_source.source AS source,
    traffic_source.medium AS medium
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
),

sessions AS (
  SELECT
    user_pseudo_id,
    session_id,
    ANY_VALUE(device)  AS device,
    ANY_VALUE(country) AS country,
    ANY_VALUE(source)  AS source,
    ANY_VALUE(medium)  AS medium,
    LOGICAL_OR(event_name = 'view_item')        AS viewed_item,
    LOGICAL_OR(event_name = 'add_to_cart')      AS added_to_cart,
    LOGICAL_OR(event_name = 'begin_checkout')   AS began_checkout,
    LOGICAL_OR(event_name = 'add_shipping_info') AS added_shipping,
    LOGICAL_OR(event_name = 'add_payment_info') AS added_payment,
    LOGICAL_OR(event_name = 'purchase')         AS purchased
  FROM events
  WHERE session_id IS NOT NULL
  GROUP BY user_pseudo_id, session_id
)

SELECT
  device,
  country,
  source,
  medium,
  COUNT(*) AS sessions,
  COUNTIF(viewed_item) AS viewed_item,
  COUNTIF(viewed_item AND added_to_cart) AS added_to_cart,
  COUNTIF(viewed_item AND added_to_cart AND began_checkout) AS began_checkout,
  COUNTIF(viewed_item AND added_to_cart AND began_checkout AND added_shipping) AS added_shipping,
  COUNTIF(viewed_item AND added_to_cart AND began_checkout AND added_shipping AND added_payment) AS added_payment,
  COUNTIF(viewed_item AND added_to_cart AND began_checkout AND added_shipping AND added_payment AND purchased) AS purchased
FROM sessions
GROUP BY device, country, source, medium
ORDER BY sessions DESC;
