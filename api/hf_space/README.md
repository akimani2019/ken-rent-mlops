---
title: Kenya Rent Prediction API
emoji: 🏠
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.33.0
python_version: "3.13"
app_file: app.py
base_path: /ui
pinned: false
license: mit
---

# Kenya house rent prediction API

FastAPI service that predicts monthly rent (KSh) for a house listing in Kenya.

- Interactive docs (Swagger UI): `/docs`
- Prediction endpoint: `POST /predict`
- Health and model info: `GET /health`
- Simple web form: `/ui`

The model was trained and selected by an Airflow + MLflow pipeline (4 hyperparameter runs, lowest test RMSE wins) and exported from the MLflow Model Registry (`kenya-rent-model@champion`).
