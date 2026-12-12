"""
Step 3: clean the raw listings and engineer features.

"""
import re

import numpy as np
import pandas as pd

from src.config import RAW_CSV, LOOKUP_CSV, CLEAN_CSV

# ---------------------------------------------------------------------------
# Settings. These are decisions from your data review.
# ---------------------------------------------------------------------------

# TODO: choose your rent range (KSh per month). Rows outside it are dropped.
MIN_RENT = 10000
MAX_RENT = 1200000

# Duplicate spellings of the same area, applied AFTER the county lookup.
AREA_FIXES = {"Nyali Area": "Nyali", "Westlands Area": "Westlands", "limuru road": "Limuru"}

# TODO: paste SUBTYPES from notebook section 6.
SUBTYPES = {
    "Maisonette": r"mais\w*n\w*t",
    "Bungalow":   r"bungalow",
    "Cottage":    r"cottage",
}

# TODO: paste AMENITIES from notebook section 6, but REMOVE "has_gym" (it is always 0).
AMENITIES = {
    "has_pool":      r"pool|swimming",
    "has_dsq":       r"dsq|\bsq\b|servant",
    "furnished":     r"furnished",
    "all_ensuite":   r"all[\s-]*en[\s-]*suite",
    "gated":         r"gated|compound",
    "premium_words": r"executive|luxur|exquisite|magnificent|deluxe|elegant",
}

FLAG_COLS = list(AMENITIES) + ["has_garden"]

# The exact columns clean.csv must have, in this order. validate.py checks these.
OUTPUT_COLS = ["beds", "type", "estate", "area", "county"] + FLAG_COLS + ["amenity_count", "price_ksh"]


# ---------------------------------------------------------------------------
# Helper functions: paste these from the notebook.
# ---------------------------------------------------------------------------

def parse_price(text):
    """'KSh 130,000' -> 130000.0 ; anything without digits -> NaN."""
    digits = re.sub(r"[^\d]", "", str(text))
    return float(digits) if digits else np.nan


def extract_beds(title):
    """'4 Bed Townhouse ...' -> 4  (notebook section 4)"""
    m = re.search(r"(\d+)\s*Bed", str(title), flags=re.I)
    return int(m.group(1)) if m else np.nan


def extract_title_type(title):
    """'4 Bed Townhouse ...' -> 'Townhouse'  (notebook section 4)"""
    m = re.search(r"Bed\s+(\w+)", str(title), flags=re.I)
    return m.group(1).title() if m else np.nan


def split_location(loc):
    """'Spring Valley, Westlands' -> ('Spring Valley', 'Westlands'). 'Lavington' -> (None, 'Lavington')."""
    parts = [p.strip() for p in str(loc).split(",") if p.strip()]
    area = parts[-1] if parts else None
    estate = parts[0] if len(parts) > 1 else None
    if estate is not None and estate.isdigit():   # '77', '000987' are not real estate names
        estate = None
    return pd.Series({"estate": estate, "area": area})


def extract_type(row_desc, title_type):
    for name, pattern in SUBTYPES.items():
        if re.search(pattern, row_desc):
            return name
    return title_type


# ---------------------------------------------------------------------------
# The function the Airflow task calls.
# ---------------------------------------------------------------------------

def clean(raw_path=RAW_CSV, lookup_path=LOOKUP_CSV, out_path=CLEAN_CSV) -> str:
    """Read raw.csv, clean it, write clean.csv and return its path."""
    df = pd.read_csv(raw_path)

    # TODO 1: drop exact duplicates, reset the index, and rename "size" to "description".
    df = df.drop_duplicates().reset_index(drop=True)
    df = df.rename(columns={"size": "description"})

    # TODO 2: create "price_ksh" with parse_price, then keep only rows between MIN_RENT and MAX_RENT.
    #         Hint: df["price_ksh"].between(MIN_RENT, MAX_RENT)
    df["price_ksh"] = df["price"].apply(parse_price)
    df = df[df["price_ksh"].between(MIN_RENT, MAX_RENT)]

    # TODO 3: create "beds" and "title_type" from "title"; drop rows where either is missing;
    #         convert "beds" to int.
    df["beds"] = df["title"].apply(extract_beds)
    df["title_type"] = df["title"].apply(extract_title_type)
    df = df.dropna(subset=["beds", "title_type"])
    df["beds"] = df["beds"].astype(int)


    # TODO 4: create "estate" and "area" from "location" with split_location.
    df[["estate", "area"]] = df["location"].apply(lambda s: pd.Series(split_location(s)))

    # TODO 5: read lookup_path and merge "county" onto df using "area" (how="left").
    #         If any county is missing afterwards, raise ValueError listing those areas,
    #         so the DAG fails loudly instead of training on bad data.
    lookup = pd.read_csv(lookup_path)
    df = df.merge(lookup[["area", "county"]], on="area", how="left")
    unmapped = sorted(df.loc[df["county"].isna(), "area"].unique())
    if unmapped:
        raise ValueError(f"Areas missing from lookup: {unmapped}")

    # TODO 6: apply AREA_FIXES to "area". 
    df["area"] = df["area"].replace(AREA_FIXES)

    # TODO 7: build lower-case text = title + " " + description, then:
    #         - "type" with extract_type (use the lower-case description)
    #         - one 0/1 column per AMENITIES pattern
    #         - "has_garden", ignoring "garden estate" / "garden city"
    #         - "amenity_count" = sum of FLAG_COLS
    text = (df["title"] + " " + df["description"]).str.lower()
    desc = df["description"].str.lower()
    df["type"] = [extract_type(d, t) for d, t in zip(desc, df["title_type"])]
    for col, pattern in AMENITIES.items():
        df[col] = text.str.contains(pattern, regex=True).astype(int)
    garden_text = text.str.replace(r"garden (estate|city)", "", regex=True)
    df["has_garden"] = garden_text.str.contains("garden").astype(int)
    df["amenity_count"] = df[FLAG_COLS].sum(axis=1)

    # Keep only the output columns, save, and return the path for the next task.
    df = df[OUTPUT_COLS]
    df.to_csv(out_path, index=False)
    print(f"Cleaned -> {len(df)} rows -> {out_path}")
    return str(out_path)
