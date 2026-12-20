# Interview Notes — Marketing Funnel & Channel ROI

## 2-minute walkthrough (learn this structure, not word-for-word)

"I analysed 30,000 daily campaign records across six platforms — Meta,
Google Search, Google Display, TikTok, Snapchat, and LinkedIn — from a
synthetic Kaggle dataset covering 2023 to 2025. The business question was
which platforms earn their budget.

The most important method decision was slicing like-for-like: revenue is
only recorded for Conversion-stage campaigns, so I compared ROAS and cost
per conversion inside that slice, and split Sales from Leads because a
sale and a lead have different values. I aggregated in SQL with CTEs and
CASE WHEN segmentation, cross-checked with pandas, and always recomputed
KPIs from summed totals rather than averaging ratios.

Google Search dominated: 6.76% CTR, 5.11% click-to-conversion, $3.90 cost
per conversion, ROAS 12.66 — it took about 22% of conversion spend and
produced about 73% of revenue. Meta was second at ROAS 2.12. LinkedIn and
Display were the problem: together 29.5% of conversion spend for 4.2% of
revenue, with LinkedIn leads costing $79 against a $22 lead value.

I recommended a holdout budget-shift test — moving 10% of LinkedIn and
Display spend to Search and Meta — rather than promising an uplift,
because search volume is finite and marginal returns will saturate. I also
dropped A/B testing and LTV:CAC from the original spec because the data
has no experiment flag and no customer identity, and I'd rather state
that than invent numbers. The data is synthetic, so I treat the levels as
benchmarks and the relative patterns and method as the real output."

## Numbers to memorise

- 30,000 rows; 2023–2025; 6 platforms; total spend $12.64M
- Conversion stage: 9,943 rows, $3.77M spend (29.8%), 308,894 conversions,
  $14.27M revenue proxy, overall ROAS 3.79, cost/conversion $12.20
- Google Search: CTR 6.76%, click→conv 5.11%, CPC $0.20, cost/conv $3.90, ROAS 12.66
- Meta ROAS 2.12; TikTok 1.59; Snapchat 1.53; Display 0.94; LinkedIn 0.36
- Sales CPA: Search $5.29, Meta $25.27, LinkedIn $432.04
- Leads CPL: Search $2.93, Meta $15.11, LinkedIn $79.46; lead value ~$22
- LinkedIn + Display: 29.5% of conversion spend, 4.2% of revenue
- November ROAS peaks: 5.70 / 6.77 / 5.61 (2023/2024/2025); yearly ROAS flat ~3.7–3.9

## Likely questions and answers

**Why only Conversion-stage rows for ROAS?**
Revenue is zero by design for Awareness/Consideration objectives. Including
them would compare objective mix, not efficiency. A platform running more
brand campaigns would look "worse" for doing its job.

**Why split Sales and Leads?**
A sale is worth $54–189 in this data depending on platform; a lead is a
~$22 proxy. Blending them makes cost-per-conversion meaningless — a cheap
lead and an expensive sale average into a number nobody can act on.

**Is cost per conversion the same as CAC?**
Not quite. True CAC needs new-customer identity. Here conversions may
include repeat buyers, so I call it CPA/CPL and CAC only as a proxy. That
distinction is in the README.

**Why is Google Search ROAS so high — is that realistic?**
Partly intent: searchers are actively looking, so CTR and conversion rate
are naturally higher. But 12.66 is inflated by the synthetic benchmark
generator. In a real account I'd expect Search to lead, not to lead by
6× over Meta. I state that limitation openly.

**Why not just move all budget to Google Search?**
Search inventory is finite — it is capped by query volume. Average ROAS
at current spend says nothing about marginal ROAS after doubling spend;
CPCs rise and you buy weaker queries. That's why the recommendation is a
10% holdout test measuring incremental returns.

**How did you compute KPIs — why not average the CTR column?**
There is no CTR column to average; I summed clicks and impressions first,
then divided. Averaging row-level ratios weights a $20 campaign the same
as a $3,000 campaign and gives a different, wrong answer.

**What SQL did you use?**
Aggregation with GROUP BY, a CTE for platform/objective rollups, CASE WHEN
for CPA/CPL labelling and ROAS efficiency tiers, and a conditional SUM to
get Google Search spend share by month. SQLite dialect; the logic ports
directly to MySQL/PostgreSQL.

**What would you do with real data next?**
Join CRM outcomes to leads (close rate, deal size) to judge LinkedIn lead
quality, add margin and refunds to move from ROAS to profit, and run an
incrementality/geo holdout test instead of trusting platform attribution.

**What was messy in the data?**
Honestly, very little — it is synthetic: no duplicates, no missing key
fields, no funnel violations. I still ran and reported those checks,
because on real platform exports that is where tracking bugs hide. Dates
needed explicit DD/MM/YYYY parsing to avoid day/month swaps.
