# Marketing Funnel & Channel ROI Analysis (Python + SQL)

Which advertising platforms actually earn their budget — and which ones
only look busy? This project analyses 30,000 daily campaign records across
six platforms, builds the funnel from impressions to conversions, and
compares channel efficiency on a like-for-like basis.

**Headline result:** Google Search is in a league of its own in this data
(ROAS 12.66, cost per conversion $3.90), Meta is a clear second
(ROAS 2.12), while LinkedIn (ROAS 0.36) and Google Display (ROAS 0.94)
together consumed $1.11M — 29.5% of Conversion-stage spend — for only
4.2% of Conversion-stage revenue. The recommendation is a controlled
budget-shift *test* toward Search and Meta, not an instant reallocation,
because search inventory is intent-limited and returns will saturate.

![Funnel conversion rates by platform](charts/01_funnel_rates_by_platform.svg)

![ROAS vs spend by platform](charts/02_roas_vs_spend.svg)

## Dataset

- **Source:** [Digital Marketing Performance Dataset](https://www.kaggle.com/datasets/alinaboulsi/digital-marketing-performance-dataset) on Kaggle
- **Licence:** CC BY-SA 4.0
- **Size:** 30,000 rows (one row = one daily campaign/ad record), 35 columns,
  1 Jan 2023 – 31 Dec 2025, MENA-region markets
- **Platforms:** Meta, Google Search, Google Display, TikTok, Snapchat, LinkedIn
- **Nature:** **Synthetic**, benchmark-based data generated for analytics
  practice. It is not real client data, and its absolute KPI levels
  (especially Google Search ROAS) reflect the generator's benchmark
  assumptions. The value of the project is the method: funnel definitions,
  like-for-like segmentation, and honest budget-test design.
- Spend is in USD. Revenue is a proxy: sales revenue for Sales campaigns,
  a lead-value proxy for Leads campaigns, and 0 for Awareness/Consideration
  objectives by design.

Raw data is not committed; see [`data/README.md`](data/README.md).

## Definitions

All KPIs are recomputed from summed totals (never averaged from row-level
ratios, which would weight tiny and huge campaigns equally).

| Metric | Formula | Meaning |
|---|---|---|
| CTR | clicks / impressions | How compelling the ad is to people who saw it |
| Click-to-conversion rate | conversions / clicks | How well the landing experience converts interest |
| CPC | spend / clicks | Cost of one visit |
| CPL | spend / conversions (Leads objective) | Cost of one lead |
| CPA | spend / conversions (Sales objective) | Cost of one sale |
| CAC (proxy) | spend / conversions | Only a proxy here — no customer identity, so new vs repeat buyers cannot be separated |
| ROAS | revenue / spend | Revenue per $1 of ad spend; below 1.0, revenue does not cover spend |
| Revenue per conversion | revenue / conversions | Average value of a sale (or lead-value proxy) |

## Method

1. **Cleaning (Python/pandas):** parsed dates with an explicit
   DD/MM/YYYY format, forced numeric types, trimmed dimension labels,
   dropped exact duplicates (0 found) and rows missing key fields
   (0 found). Funnel sanity checks found 0 rows with clicks > impressions
   or conversions > clicks.
2. **Like-for-like slicing:** revenue exists only for Conversion-stage
   campaigns (Sales/Leads objectives), so all ROAS and cost-per-conversion
   comparisons use that slice only (9,943 rows, $3.77M of the $12.64M total
   spend). Sales (CPA) and Leads (CPL) are reported separately because a
   sale and a lead are not worth the same money.
3. **SQL aggregation (SQLite):** three commented queries in [`sql/`](sql/)
   reproduce the funnel-by-platform table, add `CASE WHEN` objective
   labelling and efficiency tiers, and build the monthly trend with a
   Google Search spend-share column to separate performance from mix.
   SQL and pandas results were cross-checked and agree.
4. **Charts (Matplotlib):** funnel rates, ROAS-vs-spend, CPA vs CPL, and
   the monthly efficiency trend, saved as PNG and SVG.

Two things from the original project spec were deliberately **dropped**:
A/B-test uplift (there is no experiment/control flag in the data, so any
"uplift" would be invented) and LTV:CAC (there is no customer identity or
repeat-purchase history, so lifetime value cannot be computed). Naming
what the data cannot support is part of the analysis.

## Findings

### 1. Most spend never reaches the conversion stage
Of $12.64M total spend, Awareness took $5.32M (42.1%), Consideration
$3.55M (28.1%), and Conversion only $3.77M (29.8%). That may be a deliberate
brand strategy — but it means platform efficiency must be judged inside
each funnel stage, not overall.

### 2. Google Search dominates every funnel step (Conversion stage)

| Platform | Spend | CTR | Click→conv. | CPC | Cost/conv. | ROAS |
|---|---:|---:|---:|---:|---:|---:|
| Google Search | $818,522 | 6.76% | 5.11% | $0.20 | $3.90 | **12.66** |
| Meta | $774,571 | 1.43% | 2.53% | $0.49 | $19.52 | 2.12 |
| TikTok | $624,487 | 1.16% | 1.87% | $0.45 | $23.81 | 1.59 |
| Snapchat | $436,680 | 1.12% | 1.68% | $0.38 | $22.45 | 1.53 |
| Google Display | $348,767 | 0.83% | 1.22% | $0.52 | $42.72 | 0.94 |
| LinkedIn | $763,947 | 0.79% | 2.19% | $3.09 | $141.16 | 0.36 |

Search took 21.7% of Conversion-stage spend but produced 67.9% of
conversions and 72.6% of revenue. This is the classic intent effect:
people searching are already looking to buy, while social/display
audiences must be interrupted. The *size* of the gap is inflated by the
synthetic benchmarks; the *direction* is what real accounts usually show.

### 3. Sales and Leads tell different stories
- **Sales:** Search CPA is $5.29 (ROAS 16.78); Meta is second at $25.27
  (ROAS 2.68). LinkedIn's CPA is $432.04 — even though its revenue per
  sale ($188.56) is the highest of any platform, it cannot cover a $432
  acquisition cost (ROAS 0.44).
- **Leads:** revenue per lead is a near-identical $20–22 proxy on every
  platform, so CPL ranking *is* the ROAS ranking: Search $2.93, Meta
  $15.11, Snapchat $16.86, TikTok $18.54, Display $32.74, LinkedIn $79.46.
  A LinkedIn lead costs 3.6× its assigned value before sales follow-up.

![Cost per conversion by platform and objective](charts/03_cost_per_conversion.svg)

### 4. Efficiency is seasonal, not steadily improving
Yearly Conversion-stage ROAS was flat (3.70 in 2023, 3.91 in 2024, 3.76 in
2025), but November peaked every year (ROAS 5.70, 6.77, 5.61). Monthly
ROAS correlates 0.39 with Google Search's share of spend, so part of any
"good month" is mix, not better advertising. Budget pacing should plan
for the November peak rather than extrapolate it.

![Monthly efficiency trend](charts/04_monthly_efficiency_trend.svg)

## Recommendations (framed as tests, not promises)

1. **Budget-shift test:** move 10% of LinkedIn + Display Conversion spend
   into Google Search and Meta in matched regions/campaigns, keeping a
   holdout. Success metric: incremental conversions and revenue per dollar
   versus holdout, with CPC/CPA guardrails — Search will saturate because
   query volume is finite, so the test measures *marginal*, not average,
   returns. No uplift percentage is claimed in advance.
2. **Fix or pause LinkedIn conversion campaigns:** at CPL $79.46 against a
   ~$22 lead value, they only make sense if downstream lead quality
   (close rate, deal size) is several times better than other channels.
   Test that with CRM outcome data before renewing spend; otherwise shift
   LinkedIn to tightly targeted B2B awareness with its own KPIs.
3. **Judge Display on assisted value, not last-click ROAS:** prospecting
   display often assists conversions credited to Search. Cap Display
   prospecting, test retargeting-only pools, and measure view-through /
   assisted conversions before cutting it entirely.
4. **Plan pacing around seasonality:** reserve budget and creative
   readiness for the Q4/November peak; do not annualise November ROAS.

## Reproduce

```bash
pip install -r requirements.txt
python3 analysis.py --download   # fetch data from Kaggle (no login needed)
python3 analysis.py              # clean, run SQL, write outputs/ and charts/
```

Outputs land in `outputs/` (CSV summaries, including the SQL results) and
`charts/` (PNG + SVG). Tools are Mac-friendly: Python, pandas, Matplotlib,
and SQLite (no server install needed).

## Limitations

- Synthetic, benchmark-generated data: absolute KPI levels — above all
  Google Search ROAS of 12.66 — are generator assumptions, not market
  evidence. Conclusions are about relative patterns and method.
- Revenue for Leads is a fixed value proxy (~$20–22/lead), so lead ROAS
  adds no information beyond CPL.
- No attribution model, customer identity, margin, refunds, or repeat
  purchases: true CAC, LTV, incrementality, and profit cannot be computed.
- Platform-reported conversions can double-count across platforms in real
  accounts; here each row belongs to one platform by construction.
- MENA-region, multi-account mix: platform averages blend many advertisers,
  countries, and campaign structures.

## Resume bullet (from these results)

> Analysed 30,000 multi-platform campaign records (Python, SQL) to compare
> funnel conversion, CPA/CPL, and ROAS by channel on a like-for-like
> Conversion-stage basis; identified that LinkedIn and Display consumed
> 29.5% of conversion spend for 4.2% of revenue and designed a holdout
> budget-shift test toward Search and Meta.
