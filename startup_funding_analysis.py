"""
Indian Startup Funding - cleaning and analysis
----------------------------------------------
Works with the Kaggle "Indian Startup Funding" dataset.

Column names differ between versions of that file, so this script finds
them by keyword instead of hard-coding them. Change DATA_FILE and run.
"""

import re
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")            # needed to save charts without a screen
import matplotlib.pyplot as plt

DATA_FILE = "data/startup_funding.csv"   # <-- point this at the real CSV
CHART_DIR = "charts"

import os
os.makedirs(CHART_DIR, exist_ok=True)

# Colour slots. Blue is "number of deals" wherever it appears, so the same
# measure always looks the same; orange marks a different measure.
BLUE   = "#257de0"
ORANGE = "#f47230"
INK    = "#191919"
INK_2  = "#666666"

plt.rcParams.update({
    "figure.autolayout": True,
    "axes.grid": True, "grid.alpha": 0.25, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#cccccc",
    "axes.labelcolor": INK_2, "text.color": INK,
    "xtick.color": INK_2, "ytick.color": INK_2,
    "axes.titlecolor": INK, "font.size": 10,
})


# %%
# ---------------------------------------------------------------- STEP 1
# Load and work out which column is which.

df = pd.read_csv(DATA_FILE)
print("Rows loaded:", len(df))
print("Columns in file:", list(df.columns))


def find_col(df, *keywords):
    """Return the first column whose name contains all the keywords."""
    for col in df.columns:
        flat = re.sub(r"[^a-z]", "", col.lower())
        if all(k in flat for k in keywords):
            return col
    return None


COL_DATE   = find_col(df, "date")
COL_AMOUNT = find_col(df, "amount")
COL_CITY   = find_col(df, "city")
COL_SECTOR = find_col(df, "industry") or find_col(df, "vertical")
COL_TYPE   = find_col(df, "investment") or find_col(df, "type")
COL_NAME   = find_col(df, "startup", "name")
COL_INVEST = find_col(df, "investors")

print("\nUsing these columns:")
for label, col in [("date", COL_DATE), ("amount", COL_AMOUNT),
                   ("city", COL_CITY), ("sector", COL_SECTOR),
                   ("type", COL_TYPE), ("startup", COL_NAME),
                   ("investors", COL_INVEST)]:
    print(f"  {label:10s} -> {col}")

# Same junk appears in the startup names.
if COL_NAME:
    df[COL_NAME] = (df[COL_NAME].astype(str)
                    .str.replace(r"\\+x[0-9a-fA-F]{2}", "", regex=True)
                    .str.strip())

rows_at_start = len(df)


# %%
# ---------------------------------------------------------------- STEP 2
# Clean the dates. The real file contains typos like 05/072018 and 01/07/015.

raw_dates = df[COL_DATE].astype(str).str.strip()
raw_dates = raw_dates.str.replace("//", "/", regex=False)   # 22/01//2015

df["date_clean"] = pd.to_datetime(raw_dates, dayfirst=True,
                                  format="mixed", errors="coerce")

bad_dates = df["date_clean"].isna().sum()
print(f"\nDates that could not be parsed: {bad_dates}")

df["year"] = df["date_clean"].dt.year

# Some typos parse "successfully" into nonsense years, e.g. 01/07/015 -> year 15.
# Anything outside the dataset's real span is a parsing artefact, not a deal.
VALID_YEARS = (2010, 2025)
impossible = df["year"].notna() & ~df["year"].between(*VALID_YEARS)
print(f"Dates that parsed into impossible years: {impossible.sum()}")
df.loc[impossible, "year"] = np.nan


# %%
# ---------------------------------------------------------------- STEP 3
# Clean the amounts. They arrive as text with commas, plus words like
# "undisclosed" and "N/A".

# The source file carries mangled characters as LITERAL text, e.g. a
# non-breaking space appears as the six characters \xc2\xa0. Those contain
# digits, so stripping non-digits leaves "20" glued to the front of the
# number: \xc2\xa020,000,000 would become 2020000000 - a 100x error.
# Strip the escape sequences BEFORE pulling out digits.
ESCAPE_SEQ = r"\\+x[0-9a-fA-F]{2}"

amt = (df[COL_AMOUNT].astype(str)
         .str.replace(ESCAPE_SEQ, "", regex=True)
         .str.replace(",", "", regex=False)
         .str.replace(r"[^0-9.]", "", regex=True)
         .replace("", np.nan))

df["amount_usd"] = pd.to_numeric(amt, errors="coerce")

missing_amt = df["amount_usd"].isna().sum()
print(f"Deals with no usable amount: {missing_amt} "
      f"({missing_amt / rows_at_start:.0%} of rows)")


# %%
# ---------------------------------------------------------------- STEP 4
# Standardise city names. Bangalore and Bengaluru are the same place;
# Delhi, New Delhi, Noida, Gurgaon and Gurugram are all Delhi NCR.

CITY_MAP = {
    "bangalore": "Bengaluru", "bengaluru": "Bengaluru", "banglore": "Bengaluru",
    "delhi": "Delhi NCR", "new delhi": "Delhi NCR", "newdelhi": "Delhi NCR",
    "noida": "Delhi NCR", "gurgaon": "Delhi NCR", "gurugram": "Delhi NCR",
    "faridabad": "Delhi NCR", "ncr": "Delhi NCR", "delhi ncr": "Delhi NCR",
    "mumbai": "Mumbai", "bombay": "Mumbai", "navi mumbai": "Mumbai",
    "pune": "Pune", "hyderabad": "Hyderabad", "chennai": "Chennai",
    "kolkata": "Kolkata", "calcutta": "Kolkata",
    "ahmedabad": "Ahmedabad", "jaipur": "Jaipur", "kochi": "Kochi",
    "coimbatore": "Coimbatore", "indore": "Indore", "chandigarh": "Chandigarh",
}

# Some rows list two places, e.g. "Bangalore / Palo Alto". Keep the first.
city_raw = (df[COL_CITY].astype(str)
              .str.split("/").str[0]
              .str.strip().str.lower())

df["city_clean"] = city_raw.map(CITY_MAP).fillna(
    city_raw.str.title())

# Blank cities must stay blank, not become a city called "Nan".
blank = df[COL_CITY].isna() | city_raw.isin(["nan", "", "none"])
df.loc[blank, "city_clean"] = np.nan
print(f"Rows with no city listed: {blank.sum()}")

print(f"\nCity names before cleaning: {city_raw.nunique()}")
print(f"City names after cleaning:  {df['city_clean'].nunique()}")


# %%
# ---------------------------------------------------------------- STEP 5
# Standardise sector names. ECommerce / eCommerce / E-Commerce are one thing.

def tidy_sector(value):
    s = re.sub(r"[^a-z]", "", str(value).lower())
    if s in {"ecommerce", "ecom", "ecommercemarketplace"}:
        return "E-Commerce"
    if s in {"consumerinternet", "internet"}:
        return "Consumer Internet"
    if s in {"etech", "edtech", "education"}:
        return "EdTech"
    if s in {"fintech", "finance", "financialservices"}:
        return "FinTech"
    if s in {"nan", ""}:
        return np.nan
    if s in {"foodbeverage", "foodandbeverage", "foodandbeverages",
             "onlinefooddelivery"}:
        return "Food & Beverage"
    if s in {"it", "technology", "tech"}:
        return "Technology"
    if s in {"logistics", "logisticstech"}:
        return "Logistics"
    if s in {"healthcare", "healthandwellness", "health"}:
        return "Healthcare"
    return str(value).strip().title()


df["sector_clean"] = df[COL_SECTOR].apply(tidy_sector)

print(f"Sector names before cleaning: {df[COL_SECTOR].nunique()}")
print(f"Sector names after cleaning:  {df['sector_clean'].nunique()}")

# Look at these and add any obvious duplicates to tidy_sector() above.
print("\nMost common sector names (check these for duplicates):")
print(df["sector_clean"].value_counts().head(15).to_string())


# %%
# ---------------------------------------------------------------- STEP 6
# Analysis 1: which cities get the deals?

by_city = df["city_clean"].dropna().value_counts().head(10)
city_total = df["city_clean"].notna().sum()

ax = by_city.sort_values().plot(kind="barh", color=BLUE, figsize=(8, 5))
ax.set_xlabel("Number of funding deals")
ax.set_ylabel("")
ax.set_title(f"Delhi NCR and Bengaluru account for "
             f"{by_city.head(2).sum() / city_total:.0%} of all located deals")
plt.savefig(f"{CHART_DIR}/01_deals_by_city.png", dpi=150)
plt.close()

print("\nTop cities by deal count:")
print(by_city.head(5).to_string())


# %%
# ---------------------------------------------------------------- STEP 7
# Analysis 2: which sectors get the deals?

by_sector = (df["sector_clean"].dropna()
             .loc[lambda x: ~x.str.lower().isin(["others", "other"])]
             .value_counts().head(8))

ax = by_sector.sort_values().plot(kind="barh", color=BLUE, figsize=(8, 5))
ax.set_xlabel("Number of funding deals")
ax.set_ylabel("")
ax.set_title("Funding deals by sector")
plt.savefig(f"{CHART_DIR}/02_deals_by_sector.png", dpi=150)
plt.close()


# %%
# ---------------------------------------------------------------- STEP 8
# Analysis 3: deals and total money per year, on one chart with two axes.

per_year = df.dropna(subset=["year"]).groupby("year").agg(
    deals=("year", "size"),
    total_usd=("amount_usd", "sum"),
)
per_year.index = per_year.index.astype(int)

# Years with very few deals are undercounted, which makes BOTH the deal
# count and the total look wrong. Leave them out of the chart.
thin_years = per_year[per_year["deals"] < per_year["deals"].max() * 0.25].index
plot_years = per_year.drop(thin_years)

# Two measures on different scales never share one plot - a second y-axis
# makes the reader compare two unrelated scales by eye. Stack them instead,
# sharing the x-axis, so the same year lines up vertically.
fig, (axA, axB) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True)

axA.bar(plot_years.index, plot_years["deals"], color=BLUE, width=0.62)
axA.set_ylabel("Deals")
axA.set_ylim(0, plot_years["deals"].max() * 1.18)
for yr, v in plot_years["deals"].items():
    axA.text(yr, v, f"{v:,}", ha="center", va="bottom",
             fontsize=9, color=INK_2)

billions = plot_years["total_usd"] / 1e9
axB.bar(plot_years.index, billions, color=ORANGE, width=0.62)
axB.set_ylabel("Total raised (USD bn)")
axB.set_xlabel("Year")
axB.set_ylim(0, billions.max() * 1.18)
axB.set_xticks(plot_years.index)
for yr, v in billions.items():
    axB.text(yr, v, f"${v:.1f}B", ha="center", va="bottom",
             fontsize=9, color=INK_2)

excluded = ", ".join(str(y) for y in thin_years)
title = "More deals did not mean more money"
if excluded:
    title += f"\n{excluded} excluded - incomplete coverage in source data"
axA.set_title(title, fontsize=11, loc="left")

plt.savefig(f"{CHART_DIR}/03_funding_by_year.png", dpi=150)
plt.close()

print("\nPer year:")
print(per_year.to_string())

# The dataset stops being properly maintained near its end. Low deal counts
# in the final years are missing data, NOT a real collapse in funding.
thin = per_year[per_year["deals"] < per_year["deals"].max() * 0.25]
if not thin.empty:
    print("\n  WARNING - these years have suspiciously few deals:")
    print("  " + ", ".join(str(y) for y in thin.index))
    print("  This is almost certainly incomplete data collection, not a real")
    print("  market crash. Say so in your README, or exclude these years.")


# %%
# ---------------------------------------------------------------- STEP 9
# Analysis 4: mean vs median deal size. This is the headline finding.
# A few enormous rounds drag the mean far above any typical deal.

funded = df.dropna(subset=["amount_usd"])

overall_mean = funded["amount_usd"].mean()
overall_median = funded["amount_usd"].median()

print(f"\nMean deal size:   ${overall_mean:,.0f}")
print(f"Median deal size: ${overall_median:,.0f}")
print(f"The mean is {overall_mean / overall_median:.1f}x the median.")

top5_share = (funded["amount_usd"].nlargest(5).sum()
              / funded["amount_usd"].sum())
print(f"The 5 largest deals are {top5_share:.0%} of all capital raised.")

# Name them, so the README can say which deals rather than guessing.
print("\nThe 5 largest deals:")
for _, row in funded.nlargest(5, "amount_usd").iterrows():
    yr = int(row["year"]) if pd.notna(row["year"]) else "?"
    name = str(row[COL_NAME])[:30]
    print(f"  {name:<30} ${row['amount_usd'] / 1e6:>9,.0f}M   {yr}")

MIN_DEALS = 20   # a sector needs this many deals before it means anything

counts = funded["sector_clean"].value_counts()
big_sectors = counts.loc[counts >= MIN_DEALS].index

if len(big_sectors) < 3:          # small file: fall back to whatever we have
    MIN_DEALS = max(2, int(counts.max() * 0.3))
    big_sectors = counts.loc[counts >= MIN_DEALS].index
    print(f"  (few large sectors; threshold lowered to {MIN_DEALS} deals)")

sector_stats = (funded[funded["sector_clean"].isin(big_sectors)]
                .groupby("sector_clean")["amount_usd"]
                .agg(["count", "mean", "median"])
                .sort_values("count", ascending=False)
                .head(10))

print(f"\nSectors with at least {MIN_DEALS} funded deals: {len(big_sectors)}")

if not sector_stats.empty:
    x = np.arange(len(sector_stats))
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(x - 0.2, sector_stats["mean"] / 1e6, 0.4,
           label="Mean", color=ORANGE)
    ax.bar(x + 0.2, sector_stats["median"] / 1e6, 0.4,
           label="Median", color=BLUE)
    ax.set_xticks(x)
    ax.set_xticklabels(sector_stats.index, rotation=30, ha="right")
    ax.set_ylabel("Deal size (USD millions)")
    ax.set_title("Mean deal size is inflated by outlier rounds — "
                 "median is the honest measure")
    ax.legend(frameon=False)
    plt.savefig(f"{CHART_DIR}/04_mean_vs_median.png", dpi=150)
    plt.close()

    print("\nDeal size by sector:")
    print(sector_stats.to_string())


# %%
# ---------------------------------------------------------------- STEP 10
# Analysis 5: most active investors.

if COL_INVEST:
    investors = (df[COL_INVEST].astype(str)
                   .str.split(",")
                   .explode()
                   .str.strip())

    # These are placeholders for missing data, not actual investors.
    NOT_AN_INVESTOR = ("undisclosed", "unknown", "na", "nan", "n/a", "others", "")
    low = investors.str.lower()
    investors = investors[~low.isin(NOT_AN_INVESTOR)
                          & ~low.str.contains("undisclosed", na=False)]
    investors = investors.dropna()

    # Group case-insensitively, but display the most common original spelling
    # so acronyms survive ("SAIF Partners", not "Saif Partners").
    grouped = investors.to_frame("name")
    grouped["key"] = grouped["name"].str.lower()
    best_name = (grouped.groupby("key")["name"]
                 .agg(lambda x: x.value_counts().index[0]))
    investors = grouped["key"].map(best_name).rename("Investor")

    top_investors = investors.value_counts().head(10)

    ax = top_investors.sort_values().plot(kind="barh", color=BLUE,
                                          figsize=(8, 5))
    ax.set_xlabel("Number of deals participated in")
    ax.set_ylabel("")
    ax.set_title("Most active investors")
    plt.savefig(f"{CHART_DIR}/05_top_investors.png", dpi=150)
    plt.close()

    print("\nMost active investors:")
    print(top_investors.head(5).to_string())


# %%
# ---------------------------------------------------------------- SUMMARY
# Numbers to quote in your README.

print("\n" + "=" * 55)
print("FOR YOUR README")
print("=" * 55)
print(f"Rows in raw file:            {rows_at_start}")
print(f"Rows with unparseable dates: {bad_dates}")
print(f"Rows with no amount:         {missing_amt}")
print(f"Cities merged:               {city_raw.nunique()} -> {df['city_clean'].nunique()}")
print(f"Top 2 cities' share:         {by_city.head(2).sum() / city_total:.0%} of located deals")
print(f"Mean / median ratio:         {overall_mean / overall_median:.1f}x")
print(f"Top 5 deals' share:          {top5_share:.0%} of all capital")
print(f"\nCharts saved in ./{CHART_DIR}/")