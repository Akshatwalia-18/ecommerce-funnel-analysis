"""
User Journey Funnel Analysis - Google Merchandise Store (GA4 sample, Nov 2020 - Jan 2021)
Input : raw_session_funnel.csv (output of 03_session_funnel_v2.sql)
Output: CSV files in powerbi_data/ for the Power BI dashboard
"""
import pandas as pd
from scipy.stats import chi2_contingency

RAW = "data/raw_session_funnel.csv"
OUT = "data/powerbi_data/"

# Note: add_shipping_info fired in 100% of sessions that began checkout (same count at both
# stages), so the two are one step in this dataset and are shown as a single stage.
STAGES = ["sessions", "viewed_item", "added_to_cart", "began_checkout",
          "added_payment", "purchased"]
LABELS = {
    "sessions": "1. Session",
    "viewed_item": "2. Product View",
    "added_to_cart": "3. Add to Cart",
    "began_checkout": "4. Checkout Started",
    "added_payment": "5. Payment Info",
    "purchased": "6. Purchase",
}

df = pd.read_csv(RAW)
df["source_medium"] = df["source"] + " / " + df["medium"]
df["is_obfuscated"] = df["source_medium"].str.contains(r"data deleted|<Other>", regex=True)

# ---- overall funnel ----
total = df[STAGES].sum()
overall = pd.DataFrame({
    "stage_order": range(1, len(STAGES) + 1),
    "stage": [LABELS[s] for s in STAGES],
    "sessions": total.values,
})
overall["pct_of_previous"] = (overall.sessions / overall.sessions.shift()).round(4)
overall["pct_of_top"] = (overall.sessions / overall.sessions.iloc[0]).round(4)
overall["dropoff_from_previous"] = (1 - overall.pct_of_previous).round(4)
overall["lost_sessions"] = (overall.sessions.shift() - overall.sessions).fillna(0).astype(int)
overall.to_csv(OUT + "funnel_overall.csv", index=False)

# ---- segment tables ----
top_countries = df.groupby("country").sessions.sum().nlargest(10).index
df["country_group"] = df["country"].where(df["country"].isin(top_countries), "All other countries")

def segment_table(col, dim_name):
    g = df.groupby(col)[STAGES].sum().reset_index().rename(columns={col: "segment"})
    g.insert(0, "dimension", dim_name)
    return g

seg = pd.concat([
    segment_table("device", "Device"),
    segment_table("country_group", "Country"),
    segment_table("source_medium", "Traffic Source"),
], ignore_index=True)

obf = df.groupby("source_medium").is_obfuscated.first()
seg["is_obfuscated"] = seg.apply(
    lambda r: bool(obf.get(r.segment, False)) if r.dimension == "Traffic Source" else False, axis=1)
seg = seg[seg.sessions >= 500].reset_index(drop=True)      # drop tiny segments: too noisy

# long format for Power BI funnel visual
long = seg.melt(id_vars=["dimension", "segment", "is_obfuscated"], value_vars=STAGES,
                var_name="stage_key", value_name="sessions_reached")
long["stage"] = long.stage_key.map(LABELS)
long["stage_order"] = long.stage_key.map({s: i + 1 for i, s in enumerate(STAGES)})
base = seg.set_index(["dimension", "segment"]).sessions
long["pct_of_top"] = (long.sessions_reached /
                      long.set_index(["dimension", "segment"]).index.map(base)).round(4)
long.drop(columns="stage_key").sort_values(["dimension", "segment", "stage_order"]) \
    .to_csv(OUT + "funnel_by_segment.csv", index=False)

# summary with step rates and gap versus the overall rate
overall_conv = total.purchased / total.sessions
summary = seg.copy()
summary["view_rate"] = summary.viewed_item / summary.sessions
summary["cart_rate"] = summary.added_to_cart / summary.viewed_item
summary["checkout_rate"] = summary.began_checkout / summary.added_to_cart
summary["payment_rate"] = summary.added_payment / summary.began_checkout
summary["purchase_rate"] = summary.purchased / summary.added_payment
summary["conversion_rate"] = summary.purchased / summary.sessions
summary["gap_vs_overall_pts"] = ((summary.conversion_rate - overall_conv) * 100).round(3)

def p_value(row):
    table = [[row.purchased, row.sessions - row.purchased],
             [total.purchased - row.purchased,
              total.sessions - row.sessions - (total.purchased - row.purchased)]]
    return chi2_contingency(table)[1]

summary["p_value_vs_rest"] = summary.apply(p_value, axis=1).round(4)
summary["significant_5pct"] = summary.p_value_vs_rest < 0.05
summary = summary.round(4)
summary.to_csv(OUT + "segment_summary.csv", index=False)

# ---- impact scenarios (what-if, not forecasts) ----
purchases = total.purchased
down_from_cart = total.purchased / total.added_to_cart
down_from_payment = total.purchased / total.added_payment
organic = summary[(summary.dimension == "Traffic Source") & (summary.segment == "google / organic")].iloc[0]
direct = summary[(summary.dimension == "Traffic Source") & (summary.segment == "(direct) / (none)")].iloc[0]

scen = [
    ("Add-to-cart rate +1 point (19.7% to 20.7%)",
     total.viewed_item * 0.01 * down_from_cart),
    ("Checkout-to-payment rate +5 points",
     total.began_checkout * 0.05 * down_from_payment),
    ("Payment-to-purchase rate +5 points",
     total.added_payment * 0.05),
    ("Google organic converts as well as direct traffic",
     organic.sessions * (direct.conversion_rate - organic.conversion_rate)),
]
imp = pd.DataFrame(scen, columns=["scenario", "extra_orders"])
imp["extra_orders"] = imp.extra_orders.round(0).astype(int)
imp["pct_increase_in_orders"] = (imp.extra_orders / purchases * 100).round(1)
imp["baseline_orders"] = int(purchases)
imp.to_csv(OUT + "impact_scenarios.csv", index=False)

print(overall.to_string(index=False))
print()
print(summary[summary.dimension == "Device"][["segment", "sessions", "conversion_rate", "p_value_vs_rest"]].to_string(index=False))
print()
ts = summary[(summary.dimension == "Traffic Source") & (~summary.is_obfuscated)]
print(ts[["segment", "sessions", "conversion_rate", "payment_rate", "purchase_rate", "gap_vs_overall_pts", "p_value_vs_rest"]].to_string(index=False))
print()
print(imp.to_string(index=False))
