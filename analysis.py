"""
Marketing Funnel & Channel ROI Analysis
========================================
Dataset: Digital Marketing Performance Dataset (synthetic, MENA) from Kaggle
         https://www.kaggle.com/datasets/alinaboulsi/digital-marketing-performance-dataset
Licence: CC BY-SA 4.0

What this script does, step by step:
1. Finds the raw CSV in data/raw/ (or downloads it with --download).
2. Cleans it: parses dates, forces numeric types, drops exact duplicates and
   rows missing the fields we need, and checks basic funnel logic
   (clicks <= impressions, conversions <= clicks).
3. Loads the cleaned data into an in-memory SQLite database and runs the
   three SQL files in sql/ — the SQL does the funnel aggregation, so the
   same logic can be reused in MySQL/PostgreSQL with tiny syntax changes.
4. Computes channel KPIs with pandas (CTR, CPC, CPL, CPA/"CAC proxy", ROAS).
5. Writes summary tables to outputs/ and charts to charts/ as PNG and SVG.

Important analysis choice (read this before quoting any number):
Revenue in this dataset is only populated for Conversion-stage campaigns
(Sales and Leads objectives). Awareness/Consideration rows have revenue = 0
by design. So ROAS and cost-per-conversion are only compared WITHIN the
Conversion stage, and Sales (CPA) and Leads (CPL) are reported separately.
Comparing platforms across all rows would mostly compare their objective
mix, not their efficiency.

Run:
    python3 analysis.py --download   # first time: fetch data from Kaggle
    python3 analysis.py              # afterwards
"""

import argparse
import io
import sqlite3
import sys
import urllib.request
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no display needed; works on Mac and servers
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "data" / "raw"
RAW_FILE = RAW_DIR / "digital_marketing_dataset_30k.csv"
KAGGLE_URL = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "alinaboulsi/digital-marketing-performance-dataset"
)

# Columns the analysis needs. The raw file has 35 columns; we keep the
# useful ones so the SQLite table stays readable for a learner.
KEEP_COLUMNS = [
    "date", "country", "platform", "placement", "funnel_stage", "objective",
    "campaign_id", "spend", "impressions", "reach", "clicks",
    "conversions", "revenue",
]
NUMERIC_COLUMNS = ["spend", "impressions", "reach", "clicks", "conversions", "revenue"]


# --------------------------------------------------------------------------
# Step 1: get the data
# --------------------------------------------------------------------------
def download_dataset() -> None:
    """Download the dataset zip from Kaggle's public API (no login needed)."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading from {KAGGLE_URL} ...")
    with urllib.request.urlopen(KAGGLE_URL) as response:
        payload = response.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        archive.extract("digital_marketing_dataset_30k.csv", RAW_DIR)
    print(f"Saved {RAW_FILE}")


# --------------------------------------------------------------------------
# Step 2: clean the data
# --------------------------------------------------------------------------
def load_and_clean() -> pd.DataFrame:
    if not RAW_FILE.exists():
        sys.exit(
            f"Raw data not found at {RAW_FILE}\n"
            "Run `python3 analysis.py --download` or see data/README.md."
        )

    df = pd.read_csv(RAW_FILE, usecols=KEEP_COLUMNS)
    print(f"Loaded {len(df):,} rows, {len(df.columns)} columns")

    # Dates in the raw file are DD/MM/YYYY. Parsing with an explicit format
    # avoids silently swapping day and month.
    df["date"] = pd.to_datetime(df["date"], format="%d/%m/%Y", errors="coerce")

    # Force numeric types; anything unparseable becomes NaN and is dropped
    # below if it is in a column we depend on.
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Trim stray spaces in the text dimensions so "Meta " and "Meta"
    # do not become two separate platforms.
    for col in ["country", "platform", "placement", "funnel_stage", "objective"]:
        df[col] = df[col].astype("string").str.strip()

    before = len(df)
    df = df.drop_duplicates()
    print(f"Dropped {before - len(df):,} exact duplicate rows")

    before = len(df)
    df = df.dropna(subset=["date", "platform", "funnel_stage", "objective"] + NUMERIC_COLUMNS)
    print(f"Dropped {before - len(df):,} rows with missing key fields")

    # Funnel sanity checks. We REPORT violations instead of silently
    # deleting them, because in real ad-platform exports they usually mean
    # a tracking or attribution problem worth investigating.
    print(f"Rows where clicks > impressions: {(df['clicks'] > df['impressions']).sum():,}")
    print(f"Rows where conversions > clicks: {(df['conversions'] > df['clicks']).sum():,}")
    print(f"Rows with negative spend/revenue: {((df['spend'] < 0) | (df['revenue'] < 0)).sum():,}")

    df["month"] = df["date"].dt.to_period("M").astype(str)
    print(f"Clean data: {len(df):,} rows, {df['date'].min().date()} to {df['date'].max().date()}")
    return df


# --------------------------------------------------------------------------
# Step 3: KPI helper — one definition, used everywhere
# --------------------------------------------------------------------------
def kpi_table(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Aggregate funnel totals and derive KPIs from the TOTALS.

    KPIs are always recomputed from summed numerators/denominators
    (e.g. CTR = total clicks / total impressions), never averaged from
    row-level ratios — averaging ratios would give tiny campaigns the
    same weight as huge ones.
    """
    g = df.groupby(group_col).agg(
        rows=("spend", "size"),
        spend_usd=("spend", "sum"),
        impressions=("impressions", "sum"),
        clicks=("clicks", "sum"),
        conversions=("conversions", "sum"),
        revenue_usd=("revenue", "sum"),
    )
    g["ctr_pct"] = 100 * g["clicks"] / g["impressions"]
    g["click_to_conversion_pct"] = 100 * g["conversions"] / g["clicks"]
    g["cpc_usd"] = g["spend_usd"] / g["clicks"]
    # Cost per conversion. For Sales rows this is CPA; for Leads rows CPL.
    # It is only a CAC *proxy*: the data has no customer identity, so we
    # cannot tell new customers from repeat buyers.
    g["cost_per_conversion_usd"] = g["spend_usd"] / g["conversions"]
    g["roas"] = g["revenue_usd"] / g["spend_usd"]
    g["revenue_per_conversion_usd"] = g["revenue_usd"] / g["conversions"]
    return g.reset_index().sort_values("spend_usd", ascending=False)


# --------------------------------------------------------------------------
# Step 4: run the SQL files against SQLite
# --------------------------------------------------------------------------
def run_sql(df: pd.DataFrame) -> dict:
    conn = sqlite3.connect(":memory:")
    sql_df = df.copy()
    sql_df["date"] = sql_df["date"].dt.strftime("%Y-%m-%d")
    sql_df.to_sql("campaigns", conn, index=False)

    results = {}
    for sql_file in sorted((ROOT / "sql").glob("*.sql")):
        query = sql_file.read_text()
        results[sql_file.stem] = pd.read_sql(query, conn)
        print(f"Ran sql/{sql_file.name}: {len(results[sql_file.stem]):,} rows")
    conn.close()
    return results


# --------------------------------------------------------------------------
# Step 5: charts (PNG for slides, SVG for GitHub README rendering)
# --------------------------------------------------------------------------
def save_chart(fig, name: str) -> None:
    for ext in ("png", "svg"):
        fig.savefig(ROOT / "charts" / f"{name}.{ext}", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved charts/{name}.png and .svg")


def make_charts(platform_conv, sales, leads, monthly) -> None:
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold"})

    # Chart 1: funnel conversion rates by platform (Conversion stage only)
    d = platform_conv.sort_values("ctr_pct", ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    y = range(len(d))
    ax.barh([i + 0.2 for i in y], d["ctr_pct"], height=0.4, label="CTR: impressions → clicks (%)")
    ax.barh([i - 0.2 for i in y], d["click_to_conversion_pct"], height=0.4,
            label="Click → conversion (%)")
    ax.set_yticks(list(y), d["platform"])
    ax.set_xlabel("%")
    ax.set_title("Funnel conversion rates by platform\n(Conversion-stage campaigns only)")
    for i, (_, r) in enumerate(d.iterrows()):
        ax.text(r["ctr_pct"] + 0.1, i + 0.2, f"{r['ctr_pct']:.2f}%", va="center", fontsize=8)
        ax.text(r["click_to_conversion_pct"] + 0.1, i - 0.2,
                f"{r['click_to_conversion_pct']:.2f}%", va="center", fontsize=8)
    ax.legend(loc="lower right", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    save_chart(fig, "01_funnel_rates_by_platform")

    # Chart 2: ROAS vs spend bubble (Conversion stage). Log y-axis because
    # Google Search ROAS is far above the rest; a linear axis would squash
    # every other platform into the bottom.
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.scatter(platform_conv["spend_usd"] / 1000, platform_conv["roas"],
               s=platform_conv["revenue_usd"] / 16000, alpha=0.65)
    for _, r in platform_conv.iterrows():
        ax.annotate(r["platform"], (r["spend_usd"] / 1000, r["roas"]),
                    textcoords="offset points", xytext=(8, 6), fontsize=9)
    ax.set_yscale("log")
    ax.set_ylim(0.25, 22)
    ax.set_xlim(300, 920)
    ax.axhline(1.0, color="grey", linestyle="--", linewidth=1)
    ax.text(0.99, 0.30, "ROAS = 1 (revenue covers spend)", transform=ax.transAxes,
            ha="right", fontsize=8, color="grey")
    ax.set_xlabel("Conversion-stage spend (USD thousands)")
    ax.set_ylabel("ROAS (revenue / spend, log scale)")
    ax.set_title("ROAS vs spend by platform — bubble size = revenue\n(Conversion-stage campaigns only)")
    ax.spines[["top", "right"]].set_visible(False)
    save_chart(fig, "02_roas_vs_spend")

    # Chart 3: cost per conversion, Sales (CPA) vs Leads (CPL), log scale
    merged = sales.set_index("platform")["cost_per_conversion_usd"].rename("Sales CPA").to_frame()
    merged["Leads CPL"] = leads.set_index("platform")["cost_per_conversion_usd"]
    merged = merged.sort_values("Sales CPA", ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    y = range(len(merged))
    ax.barh([i + 0.2 for i in y], merged["Sales CPA"], height=0.4, label="Sales: cost per conversion (CPA)")
    ax.barh([i - 0.2 for i in y], merged["Leads CPL"], height=0.4, label="Leads: cost per lead (CPL)")
    ax.set_yticks(list(y), merged.index)
    ax.set_xscale("log")
    ax.set_xlabel("USD per conversion (log scale)")
    ax.set_title("Cost per conversion by platform and objective")
    for i, (_, r) in enumerate(merged.iterrows()):
        ax.text(r["Sales CPA"] * 1.08, i + 0.2, f"${r['Sales CPA']:,.0f}", va="center", fontsize=8)
        ax.text(r["Leads CPL"] * 1.08, i - 0.2, f"${r['Leads CPL']:,.0f}", va="center", fontsize=8)
    ax.legend(loc="lower right", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    save_chart(fig, "03_cost_per_conversion")

    # Chart 4: monthly ROAS and cost per conversion trend (Conversion stage)
    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.plot(monthly["month"], monthly["roas"], marker="o", ms=3, color="#1f4e79", label="ROAS")
    ax1.set_ylabel("ROAS", color="#1f4e79")
    ax1.tick_params(axis="x", rotation=60, labelsize=8)
    ax1.set_xticks(range(0, len(monthly), 3), monthly["month"][::3])
    ax2 = ax1.twinx()
    ax2.plot(monthly["month"], monthly["cost_per_conversion_usd"], marker="s", ms=3,
             color="#c0504d", label="Cost per conversion (USD)")
    ax2.set_ylabel("Cost per conversion (USD)", color="#c0504d")
    ax1.set_title("Monthly efficiency trend (Conversion-stage campaigns)")
    ax1.spines["top"].set_visible(False)
    ax2.spines["top"].set_visible(False)
    save_chart(fig, "04_monthly_efficiency_trend")


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true",
                        help="Download the dataset from Kaggle first")
    args = parser.parse_args()

    if args.download:
        download_dataset()

    df = load_and_clean()
    (ROOT / "outputs").mkdir(exist_ok=True)
    (ROOT / "charts").mkdir(exist_ok=True)

    # Like-for-like slices. Revenue exists only in the Conversion stage,
    # so efficiency comparisons use that slice; Sales and Leads are split
    # because a sale and a lead are not worth the same money.
    conversion = df[df["funnel_stage"] == "Conversion"]
    sales = conversion[conversion["objective"] == "Sales"]
    leads = conversion[conversion["objective"] == "Leads"]

    tables = {
        "funnel_stage_summary": kpi_table(df, "funnel_stage"),
        "platform_conversion_stage": kpi_table(conversion, "platform"),
        "platform_sales_objective": kpi_table(sales, "platform"),
        "platform_leads_objective": kpi_table(leads, "platform"),
        "monthly_conversion_stage": kpi_table(conversion, "month").sort_values("month"),
    }
    # SQL results are saved too, so a reviewer can compare the SQL and
    # pandas routes to the same numbers.
    for name, table in run_sql(df).items():
        tables[f"sql_{name}"] = table

    for name, table in tables.items():
        table.to_csv(ROOT / "outputs" / f"{name}.csv", index=False, float_format="%.4f")
        print(f"Wrote outputs/{name}.csv ({len(table):,} rows)")

    make_charts(
        tables["platform_conversion_stage"],
        tables["platform_sales_objective"],
        tables["platform_leads_objective"],
        tables["monthly_conversion_stage"],
    )

    # Headline numbers for the terminal (and for checking the README).
    total_spend = df["spend"].sum()
    conv_spend = conversion["spend"].sum()
    print("\n=== Headline numbers ===")
    print(f"Rows: {len(df):,} | Total spend: ${total_spend:,.0f} | "
          f"Conversion-stage spend: ${conv_spend:,.0f} ({100 * conv_spend / total_spend:.1f}%)")
    print(tables["platform_conversion_stage"][
        ["platform", "spend_usd", "ctr_pct", "click_to_conversion_pct",
         "cpc_usd", "cost_per_conversion_usd", "roas"]
    ].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
