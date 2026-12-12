"""Shared file paths, so every task agrees on where data lives."""
import os
from pathlib import Path

# Inside the Airflow containers, ./data is mounted at /opt/airflow/data (see docker-compose.yaml).
DATA_DIR = Path(os.environ.get("DATA_DIR", "/opt/airflow/data"))

RAW_JSON = DATA_DIR / "houses-for-rent.json"        # the original download
LOOKUP_CSV = DATA_DIR / "area_county_lookup.csv"    # our area -> county table
RAW_CSV = DATA_DIR / "raw.csv"                      # written by ingest
CLEAN_CSV = DATA_DIR / "clean.csv"                  # written by clean, checked by validate
# Paste everything below at the END of your existing src/config.py

# Written by split (Part 3)
TRAIN_CSV = DATA_DIR / "train.csv"
TEST_CSV = DATA_DIR / "test.csv"
HOLDOUT_CSV = DATA_DIR / "holdout.csv"   # "unseen" listings kept for the FastAPI test

# MLflow names
EXPERIMENT_NAME = "kenya-rent"
MODEL_NAME = "kenya-rent-model"
CHAMPION_ALIAS = "champion"

# The hyperparameter search space: one MLflow run per entry.
PARAM_GRID = [
    {"model": "random_forest", "n_estimators": 200, "max_depth": 8},
    {"model": "random_forest", "n_estimators": 400, "max_depth": 16},
    {"model": "gradient_boosting", "n_estimators": 300, "max_depth": 3, "learning_rate": 0.05},
    {"model": "gradient_boosting", "n_estimators": 200, "max_depth": 4, "learning_rate": 0.1},
]
