"""
Step 8: serve the champion model with FastAPI.

On startup the app loads  models:/kenya-rent-model@champion  from the MLflow Model Registry,
so whichever run the Airflow DAG picked last is the one being served.

Run (inside Docker Compose):  the "api" service starts it on http://localhost:8000
Swagger UI (for the screenshot): http://localhost:8000/docs
"""
import os
from contextlib import asynccontextmanager
from typing import Literal

import mlflow
import mlflow.sklearn
import pandas as pd
from fastapi import FastAPI, HTTPException
from mlflow import MlflowClient
from pydantic import BaseModel, Field

MODEL_NAME = "kenya-rent-model"
ALIAS = "champion"

# The model, loaded once at startup and reused for every request.
state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://mlflow:5000"))
    version = MlflowClient().get_model_version_by_alias(MODEL_NAME, ALIAS)
    # TODO 1: load the champion model from the registry into state["model"].
    #   The URI format is  models:/<model name>@<alias>  ->  f"models:/{MODEL_NAME}@{ALIAS}"
    #   Use mlflow.sklearn.load_model(...)
    state["model"] = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}@{ALIAS}")
    state["version"] = version.version
    state["run_id"] = version.run_id
    print(f"Loaded {MODEL_NAME} v{version.version} (run {version.run_id})")
    yield
    state.clear()


app = FastAPI(
    title="Kenya house rent prediction",
    description="Predicts monthly rent (KSh) for a house listing, using the champion model from MLflow.",
    version="1.0",
    lifespan=lifespan,
)


class Listing(BaseModel):
    """One house listing. Field names match the columns the model was trained on."""
    beds: int = Field(ge=1, le=15, description="Number of bedrooms")
    type: Literal["House", "Townhouse", "Villa", "Maisonette", "Bungalow", "Cottage"]
    area: str = Field(description="Area, e.g. Westlands, Karen, Kiambu Road, Nyali")
    county: str = Field(description="County, e.g. Nairobi, Kiambu, Mombasa")
    has_pool: bool = False
    has_dsq: bool = False
    furnished: bool = False
    all_ensuite: bool = False
    gated: bool = False
    premium_words: bool = False
    has_garden: bool = False

    model_config = {
        "json_schema_extra": {
            "examples": [{
                "beds": 4, "type": "Townhouse", "area": "Lavington", "county": "Nairobi",
                "has_pool": False, "has_dsq": True, "furnished": False, "all_ensuite": True,
                "gated": True, "premium_words": False, "has_garden": True,
            }]
        }
    }


class Prediction(BaseModel):
    predicted_rent_ksh: float
    model_name: str
    model_version: str


FLAGS = ["has_pool", "has_dsq", "furnished", "all_ensuite", "gated", "premium_words", "has_garden"]


@app.get("/health")
def health():
    """Quick check that the API is up and which model version it serves."""
    return {"status": "ok", "model": MODEL_NAME, "version": state.get("version")}


@app.post("/predict", response_model=Prediction)
def predict(listing: Listing):
    """Predict the monthly rent for one listing."""
    if "model" not in state:
        raise HTTPException(status_code=503, detail="Model not loaded")

    row = listing.model_dump()            # the request as a plain dict, e.g. {"beds": 4, "type": "House", ...}

    # TODO 2: the model was trained on 0/1 flags, but the API accepts true/false.
    #   Loop over FLAGS and convert each one:  row[f] = int(row[f])
    for f in FLAGS:
        row[f] = int(row[f])

    # TODO 3: add "amenity_count" = the sum of the flag values in row.
    #   (We compute it here so it always matches the flags the caller sent.)
    row["amenity_count"] = sum(row[f] for f in FLAGS)

    # TODO 4: predict. The model expects a DataFrame with ONE row:
    #   rent = float(state["model"].predict(pd.DataFrame([row]))[0])
    rent = float(state["model"].predict(pd.DataFrame([row]))[0])

    return Prediction(
        predicted_rent_ksh=round(rent, -2),   # nearest KSh 100
        model_name=MODEL_NAME,
        model_version=str(state["version"]),
    )
