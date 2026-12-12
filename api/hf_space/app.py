"""
Hugging Face Space version of the Kenya rent prediction API (Gradio SDK, free tier).

Hugging Face runs this file with `python app.py`. We start our own FastAPI app on port 7860,
so /docs (Swagger UI), /predict and /health work exactly as in Part 4, and we also mount a
small Gradio form at /ui for people who just want to click.

Same API as api/main.py, but instead of asking the MLflow registry for the champion model
(MLflow isn't running on Hugging Face), it loads the copy exported by api/export_model.py:
    model.joblib      the trained pipeline (one-hot encoding + model + log transform)
    model_info.json   which MLflow model version / run it came from, and its metrics
"""
import json
from contextlib import asynccontextmanager
from typing import Literal

import gradio as gr
import joblib
import pandas as pd
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

MODEL_NAME = "kenya-rent-model"

# The model, loaded once at startup and reused for every request.
state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    info = json.load(open("model_info.json"))
    state["model"] = joblib.load("model.joblib")
    state["version"] = info["model_version"]
    state["info"] = info
    print(f"Loaded {MODEL_NAME} v{info['model_version']} (MLflow run {info['mlflow_run_id']})")
    yield
    state.clear()


app = FastAPI(
    title="Kenya house rent prediction",
    description="Predicts monthly rent (KSh) for a house listing in Kenya. Model: the champion from the MLflow registry of the kenya-rent-mlops pipeline (Airflow + MLflow).",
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
    info = state.get("info", {})
    return {
        "status": "ok",
        "model": MODEL_NAME,
        "version": state.get("version"),
        "mlflow_run_id": info.get("mlflow_run_id"),
        "test_metrics": info.get("metrics"),
    }


@app.post("/predict", response_model=Prediction)
def predict(listing: Listing):
    """Predict the monthly rent for one listing."""
    if "model" not in state:
        raise HTTPException(status_code=503, detail="Model not loaded")

    row = listing.model_dump()
    for f in FLAGS:                       # the model was trained on 0/1, not True/False
        row[f] = int(row[f])
    row["amenity_count"] = sum(row[f] for f in FLAGS)   # computed here, so it always matches the flags

    rent = float(state["model"].predict(pd.DataFrame([row]))[0])
    return Prediction(
        predicted_rent_ksh=round(rent, -2),   # nearest KSh 100
        model_name=MODEL_NAME,
        model_version=str(state["version"]),
    )


# ---------------------------------------------------------------------------
# A simple web form at /ui that calls the same predict() function.
# ---------------------------------------------------------------------------
TYPES = ["House", "Townhouse", "Villa", "Maisonette", "Bungalow", "Cottage"]


def predict_from_form(beds, type_, area, county, amenities):
    listing = Listing(beds=int(beds), type=type_, area=area, county=county,
                      **{f: (f in amenities) for f in FLAGS})
    result = predict(listing)
    return f"KSh {result.predicted_rent_ksh:,.0f} per month  (model v{result.model_version})"


with gr.Blocks(title="Kenya rent prediction") as demo:
    gr.Markdown("# Kenya house rent prediction\nFill in a listing and click Predict. "
                "Developers: the REST API is at `/predict`, with Swagger UI at `/docs`.")
    with gr.Row():
        beds = gr.Number(label="Bedrooms", value=4, precision=0, minimum=1, maximum=15)
        type_ = gr.Dropdown(TYPES, label="Type", value="House")
    with gr.Row():
        area = gr.Textbox(label="Area", value="Karen")
        county = gr.Textbox(label="County", value="Nairobi")
    amenities = gr.CheckboxGroup(FLAGS, label="Amenities", value=["has_garden"])
    button = gr.Button("Predict", variant="primary")
    output = gr.Textbox(label="Predicted rent")
    button.click(predict_from_form, [beds, type_, area, county, amenities], output)

app = gr.mount_gradio_app(app, demo, path="/ui")

if __name__ == "__main__":
    # Hugging Face expects the app on port 7860
    uvicorn.run(app, host="0.0.0.0", port=7860)
