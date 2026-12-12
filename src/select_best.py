"""
Step 7: pick the run with the lowest RMSE and register it in the MLflow Model Registry
with the alias "champion". FastAPI (Part 4) will load  models:/kenya-rent-model@champion.
"""
import os

import mlflow
from mlflow import MlflowClient

from src.config import MODEL_NAME, CHAMPION_ALIAS


def select_best(results: list[dict]) -> dict:
    """`results` is the list of dicts returned by every train_one() call."""
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://mlflow:5000"))
    client = MlflowClient()

    # Print a small leaderboard in the task log (nice for the write-up).
    for r in sorted(results, key=lambda r: r["rmse"]):
        print(f"{r['run_id']}  rmse={r['rmse']:,.0f}  mae={r['mae']:,.0f}  r2={r['r2']:.3f}")

    # TODO 1: best = the dict in `results` with the LOWEST "rmse".
    #         Hint: min(results, key=lambda r: r["rmse"])
    best = min(results, key=lambda r: r["rmse"])

    # TODO 2: register the best model:
    #         version = mlflow.register_model(best["model_uri"], MODEL_NAME)
    version = mlflow.register_model(best["model_uri"], MODEL_NAME)

    # TODO 3: point the alias at that version:
    client.set_registered_model_alias(MODEL_NAME, CHAMPION_ALIAS, version.version)

    # TODO 4 (optional): tag the winning run so it stands out in the runs table:
    client.set_tag(best["run_id"], "champion", "true")

    print(f"Best run {best['run_id']} registered as {MODEL_NAME} v{version.version} @{CHAMPION_ALIAS}")
    return {"run_id": best["run_id"], "version": version.version, "rmse": best["rmse"]}
