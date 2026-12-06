-- Step 1: see which events exist in the dataset (run this first)
-- Dataset: Google Merchandise Store, GA4 obfuscated sample (Nov 2020 - Jan 2021)
SELECT
  event_name,
  COUNT(*) AS events,
  COUNT(DISTINCT user_pseudo_id) AS users
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
GROUP BY event_name
ORDER BY events DESC;
