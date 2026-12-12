"""
Export the champion model from the MLflow registry into a single file for Hugging Face.

Run inside the api container (it can reach MLflow and has the same library versions):
    docker compose exec api python -m api.export_model
Writes:  api/hf_space/model.joblib  and  api/hf_space/model_info.json
"""
import json
import os
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import numpy
import pandas
import sklearn
from mlflow import MlflowClient

MODEL_NAME = "kenya-rent-model"
ALIAS = "champion"
OUT_DIR = Path(__file__).parent / "hf_space"

mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://mlflow:5000"))
client = MlflowClient()
version = client.get_model_version_by_alias(MODEL_NAME, ALIAS)
run = client.get_run(version.run_id)
model = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}@{ALIAS}")

OUT_DIR.mkdir(exist_ok=True)
joblib.dump(model, OUT_DIR / "model.joblib")
info = {
    "model_name": MODEL_NAME,
    "model_version": str(version.version),
    "mlflow_run_id": version.run_id,
    "params": run.data.params,
    "metrics": run.data.metrics,
    "library_versions": {"scikit-learn": sklearn.__version__, "numpy": numpy.__version__, "pandas": pandas.__version__},
}
(OUT_DIR / "model_info.json").write_text(json.dumps(info, indent=2))

print(f"Exported {MODEL_NAME} v{version.version} -> {OUT_DIR / 'model.joblib'}")
print("Put these exact versions in hf_space/requirements.txt:")
for lib, v in info["library_versions"].items():
    print(f"  {lib}=={v}")
