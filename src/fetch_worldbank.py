"""
Download indicators from the World Bank API and save them as tidy CSV files.

Run from the project root:
    python src/fetch_worldbank.py

Outputs:
    data/raw/<indicator>.csv         one file per indicator, as returned by the API
    data/raw/countries.csv           country metadata (region, income level)
    data/processed/panel_long.csv    one row per country-year-indicator
    data/processed/panel_wide.csv    one row per country-year, one column per indicator
"""

from __future__ import annotations  # lets the type hints work on Python 3.8 and 3.9

from pathlib import Path
import time

import pandas as pd
import requests

BASE_URL = "https://api.worldbank.org/v2"

# Indicator code -> short column name. Add or swap indicators here.
INDICATORS = {
    "NY.GDP.PCAP.PP.KD": "gdp_pc_ppp",       # GDP per capita, PPP (constant intl $)
    "SP.DYN.LE00.IN": "life_expectancy",     # Life expectancy at birth (years)
    "SP.POP.TOTL": "population",             # Population, total
    "SL.UEM.TOTL.ZS": "unemployment_pct",    # Unemployment (% of labour force)
    "SP.URB.TOTL.IN.ZS": "urban_pct",        # Urban population (% of total)
    "SP.DYN.CONU.ZS": "contraceptive_prev"   # Contraceptive prevalence, any method   
}

START_YEAR, END_YEAR = 1990, 2024

# Paths are built from this file's location, so the data always lands in
# <project>/data/ no matter which folder the script is run from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def get_all_pages(url: str, params: dict | None = None) -> list[dict]:
    """Call a World Bank endpoint and follow pagination until every record is collected."""
    params = {**(params or {}), "format": "json", "per_page": 1000}
    records, page = [], 1

    while True:
        params["page"] = page
        response = requests.get(url, params=params, timeout=60)
        response.raise_for_status()
        payload = response.json()

        # A valid response is [metadata, records]. Errors come back as a single message object.
        if len(payload) < 2 or payload[1] is None:
            raise ValueError(f"No data returned from {url}: {payload[0]}")

        meta, rows = payload
        records.extend(rows)

        if page >= int(meta["pages"]):
            break
        page += 1
        time.sleep(0.2)  # be polite to the API

    return records


def fetch_countries() -> pd.DataFrame:
    """Country metadata. Regional aggregates (e.g. 'Euro area') are flagged so they can be removed."""
    rows = get_all_pages(f"{BASE_URL}/country")
    df = pd.json_normalize(rows)
    df = df.rename(columns={
        "id": "iso3",
        "name": "country",
        "region.value": "region",
        "incomeLevel.value": "income_level",
    })
    df["is_aggregate"] = df["region"].eq("Aggregates")
    return df[["iso3", "country", "region", "income_level", "is_aggregate"]]


def fetch_indicator(code: str) -> pd.DataFrame:
    """All countries and aggregates for one indicator, START_YEAR to END_YEAR."""
    url = f"{BASE_URL}/country/all/indicator/{code}"
    rows = get_all_pages(url, {"date": f"{START_YEAR}:{END_YEAR}"})
    df = pd.json_normalize(rows)
    df = df.rename(columns={
        "countryiso3code": "iso3",
        "date": "year",
        "indicator.id": "indicator_code",
    })
    return df[["iso3", "year", "indicator_code", "value"]]


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    print("Fetching country metadata...")
    countries = fetch_countries()
    countries.to_csv(RAW_DIR / "countries.csv", index=False)

    frames = []
    for code, name in INDICATORS.items():
        print(f"Fetching {code} ({name})...")
        df = fetch_indicator(code)
        df.to_csv(RAW_DIR / f"{code}.csv", index=False)
        df["indicator"] = name
        frames.append(df)

    # Long format: one row per country-year-indicator
    long = pd.concat(frames, ignore_index=True)
    long["year"] = long["year"].astype(int)
    long = long.merge(countries, on="iso3", how="inner")   # drops rows with no ISO3 code
    long = long[~long["is_aggregate"]].drop(columns="is_aggregate")
    long.to_csv(PROCESSED_DIR / "panel_long.csv", index=False)

    # Wide format: one row per country-year, one column per indicator
    wide = (
        long.pivot_table(
            index=["iso3", "country", "region", "income_level", "year"],
            columns="indicator",
            values="value",
        )
        .reset_index()
        .rename_axis(columns=None)
    )
    wide.to_csv(PROCESSED_DIR / "panel_wide.csv", index=False)

    print(f"\nSaved files to: {PROCESSED_DIR}")
    print(f"Done: {wide['iso3'].nunique()} countries, "
          f"{wide['year'].min()}-{wide['year'].max()}, {len(wide):,} country-years.")
    print("Share of missing values per indicator:")
    print(wide[list(INDICATORS.values())].isna().mean().round(2).to_string())


if __name__ == "__main__":
    main()
