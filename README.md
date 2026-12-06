# E-Commerce User Journey Funnel Analysis

Where do online shoppers drop off, and which traffic segments convert worst? This project builds a strict conversion funnel from real GA4 event data (SQL + BigQuery), analyses it in Python, and presents it in an interactive Power BI dashboard with business-impact estimates.

## Dashboard
![Funnel Overview](screenshots/01_funnel_overview.png)
![Segment Analysis](screenshots/02_segment_analysis.png)
![Impact Analysis](screenshots/03_impact_analysis.png)
![Business Insights](screenshots/04_business_insights.png)

## Data
Google Merchandise Store, GA4 obfuscated sample e-commerce dataset (BigQuery public data), 1 Nov 2020 to 31 Jan 2021. 360,129 sessions.

## Method
1. **SQL (BigQuery):** built one row per session with a flag for each funnel event, then counted a session at a stage only if it also reached every earlier stage (a "strict" funnel). See `sql/`.
2. **Python:** `analysis.py` computes stage conversion and drop-off, segment tables (device, country, traffic source), chi-square significance tests against the rest of the traffic, and what-if scenarios.
3. **Power BI:** four-page report built on the CSVs in `data/powerbi_data/`.

Funnel: Session → Product View → Add to Cart → Checkout Started → Payment Info → Purchase.
`begin_checkout` and `add_shipping_info` fired together in every session, so they are treated as one stage.

## Key findings
| Stage | Sessions | Rate from previous stage |
|---|---|---|
| Session | 360,129 | – |
| Product View | 77,020 | 21.4% |
| Add to Cart | 15,173 | 19.7% |
| Checkout Started | 5,959 | 39.3% |
| Payment Info | 3,858 | 64.7% |
| Purchase | 2,848 | 73.8% |

- Overall conversion is 0.79%.
- 80% of product viewers never add to cart; 35% of checkout sessions stall before payment; 26% of payment sessions do not complete a purchase.
- **Device and country differences are not statistically significant** (for example mobile 0.82% vs desktop 0.77%, p = 0.07).
- **Traffic source is the main driver:** Google organic converts at 0.65% and Google paid at 0.59%, versus 1.20% for referral traffic from the store's own site (all significantly different, p < 0.01).

## What-if scenarios (not forecasts)
Each scenario is measured separately against the 2,848-order baseline and the scenarios overlap, so they must not be added together.

| Scenario | Extra orders | Increase |
|---|---|---|
| Checkout-to-payment +5 points | ~220 | +7.7% |
| Payment-to-purchase +5 points | ~193 | +6.8% |
| Add-to-cart rate +1 point | ~145 | +5.1% |
| Google organic converts like direct traffic | ~135 | +4.7% |

## Recommendations (hypotheses to A/B test)
- Product page: clearer CTA placement, sticky add-to-cart button, delivery and shipping info shown early.
- Checkout: fewer form fields, guest checkout, show the total cost early.
- Payment: more payment options, trust signals, clearer error messages, retarget abandoned checkouts.
- Google organic and paid: review landing pages and keyword intent.

## Limitations
- Traffic source in GA4 exports is the user's first-touch source, not the source of each session.
- `(data deleted)` and `<Other>` sources are anonymised in the dataset and excluded from source conclusions.
- Counts are orders, not revenue. Three months of data from one store.
- Recommendations are hypotheses; this analysis cannot prove cause.

## Repository
```
sql/            BigQuery queries (event check, funnel pulls)
data/           raw session-level funnel export and Power BI input CSVs
analysis.py     Python analysis that produces data/powerbi_data/
dashboard/      Power BI report (.pbix)
screenshots/    dashboard page screenshots
```
Run with `pip install pandas scipy` then `python analysis.py` from the repository root.
