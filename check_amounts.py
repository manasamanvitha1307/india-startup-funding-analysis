"""
One-off diagnostic. Shows the RAW text in the amount column for the biggest
deals, so we can see what the source file actually says.

Put this next to startup_funding_analysis.py and run:
    python check_amounts.py
"""

import re
import pandas as pd

DATA_FILE = "data/startup_funding.csv"   # <-- your real CSV

df = pd.read_csv(DATA_FILE)


def find_col(df, *keywords):
    for col in df.columns:
        flat = re.sub(r"[^a-z]", "", col.lower())
        if all(k in flat for k in keywords):
            return col
    return None


COL_AMOUNT = find_col(df, "amount")
COL_NAME = find_col(df, "startup", "name")
COL_DATE = find_col(df, "date")

# Same cleaning the main script does
amt = (df[COL_AMOUNT].astype(str)
       .str.replace(",", "", regex=False)
       .str.replace(r"[^0-9.]", "", regex=True)
       .replace("", None))
df["amount_usd"] = pd.to_numeric(amt, errors="coerce")

top = df.nlargest(12, "amount_usd")

print(f"Amount column is: {COL_AMOUNT!r}")
print(f"Name column is:   {COL_NAME!r}")
print("\n" + "=" * 78)
print("THE 12 LARGEST DEALS - raw source text vs what cleaning produced")
print("=" * 78)

for i, (_, row) in enumerate(top.iterrows(), 1):
    print(f"\n{i}. name (raw)   : {row[COL_NAME]!r}")
    print(f"   amount (raw) : {row[COL_AMOUNT]!r}")
    print(f"   amount (num) : {row['amount_usd']:,.0f}")
    print(f"   date (raw)   : {row[COL_DATE]!r}")

# How many names carry hidden whitespace characters?
names = df[COL_NAME].astype(str)
weird = names[names.str.contains(r"[\xa0\u200b]|\\x", regex=True, na=False)]
print("\n" + "=" * 78)
print(f"Names containing hidden/escaped characters: {len(weird)}")
for n in weird.head(8):
    print(f"   {n!r}")
