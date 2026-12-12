"""
Step 4: check clean.csv before training. If any check fails, the task fails and the DAG stops.

Uses Pandera: you describe what each column must look like, and Pandera checks every row.
Two columns are done as examples. Fill in the TODOs.
"""
import pandas as pd
from pandera.pandas import Check, Column, DataFrameSchema

from src.config import CLEAN_CSV, LOOKUP_CSV
from src.clean import FLAG_COLS, MIN_RENT, MAX_RENT


def build_schema(allowed_counties):
    flag = Column(int, Check.isin([0, 1]))   # reusable rule for every 0/1 amenity column

    return DataFrameSchema(
        {
            # Example 1: beds must be a whole number between 1 and 15.
            "beds": Column(int, Check.in_range(1, 15)),

            # Example 2: estate is text and may be empty (nullable).
            "estate": Column(str, nullable=True),

            # "type"   -> text, one of the 6 types (House, Townhouse, Villa, Maisonette, Bungalow, Cottage)
            "type": Column(str, Check.isin(["House", "Townhouse", "Villa", "Maisonette", "Bungalow", "Cottage"])),

            # TODO: "area"   -> text, not empty
            "area": Column(str, nullable=False),

            # TODO: "county" -> text, must be in allowed_counties
            "county": Column(str, Check.isin(allowed_counties)),

            # Every amenity flag must be 0 or 1. (The ** unpacks a dict into this dict.)
            **{c: flag for c in FLAG_COLS},

            # TODO: "amenity_count" -> int between 0 and len(FLAG_COLS)
            "amenity_count": Column(int, Check.in_range(0, len(FLAG_COLS))),

            # TODO: "price_ksh"     -> float between MIN_RENT and MAX_RENT
            "price_ksh": Column(float, Check.in_range(MIN_RENT, MAX_RENT)),
        },
        strict=True,   # fail if clean.csv has any column not listed above
        # A whole-table check: catch the case where cleaning threw away almost everything.
        checks=Check(lambda df: len(df) >= 500, error="fewer than 500 rows after cleaning"),
    )


def validate(clean_path=CLEAN_CSV, lookup_path=LOOKUP_CSV) -> str:
    df = pd.read_csv(clean_path)
    counties = sorted(pd.read_csv(lookup_path)["county"].unique())
    # lazy=True reports ALL problems at once instead of stopping at the first.
    build_schema(counties).validate(df, lazy=True)
    print(f"Validation passed: {len(df)} rows, {df.shape[1]} columns")
    return str(clean_path)
