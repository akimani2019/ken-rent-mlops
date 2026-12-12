"""Step 2: load the raw JSON listings and save them as a CSV."""
import pandas as pd

from src.config import RAW_JSON, RAW_CSV


def ingest(json_path=RAW_JSON, out_path=RAW_CSV) -> str:
    df = pd.read_json(json_path)
    if df.empty:
        raise ValueError(f"No rows found in {json_path}")
    df.to_csv(out_path, index=False)
    print(f"Ingested {len(df)} rows -> {out_path}")
    return str(out_path)
