"""Shared file paths, so every task agrees on where data lives."""
import os
from pathlib import Path

# Inside the Airflow containers, ./data is mounted at /opt/airflow/data (see docker-compose.yaml).
DATA_DIR = Path(os.environ.get("DATA_DIR", "/opt/airflow/data"))

RAW_JSON = DATA_DIR / "houses-for-rent.json"        # the original download
LOOKUP_CSV = DATA_DIR / "area_county_lookup.csv"    # our area -> county table
RAW_CSV = DATA_DIR / "raw.csv"                      # written by ingest
CLEAN_CSV = DATA_DIR / "clean.csv"                  # written by clean, checked by validate
