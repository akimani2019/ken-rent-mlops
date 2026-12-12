"""
Step 6: train one model per hyperparameter set and log each as an MLflow run.

The model-building part is done for you. Your TODOs are the MLflow parts,
which are exactly what the assignment marks: params, metrics and the model artifact.
"""
import os

import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from src.config import EXPERIMENT_NAME
from src.clean import FLAG_COLS

TARGET = "price_ksh"
CATEGORICAL = ["type", "area", "county"]          # estate is left out: too many one-off names
NUMERIC = ["beds", "amenity_count"] + FLAG_COLS
FEATURES = CATEGORICAL + NUMERIC


def build_pipeline(params: dict) -> TransformedTargetRegressor:
    """Preprocessing + model in one object, so FastAPI can later feed it raw columns."""
    preprocess = ColumnTransformer([
        # One-hot encode categories. Areas/counties with < 10 listings share one "infrequent"
        # column, and a category never seen in training maps to it instead of crashing.
        ("cat", OneHotEncoder(min_frequency=10, handle_unknown="infrequent_if_exist"), CATEGORICAL),
        ("num", "passthrough", NUMERIC),
    ])
    p = {k: v for k, v in params.items() if k != "model"}
    if params["model"] == "random_forest":
        model = RandomForestRegressor(random_state=42, n_jobs=-1, **p)
    else:
        model = GradientBoostingRegressor(random_state=42, **p)
    # Learn log(rent) so a few mansions don't dominate; predictions come back in KSh.
    return TransformedTargetRegressor(
        regressor=Pipeline([("prep", preprocess), ("model", model)]),
        func=np.log1p, inverse_func=np.expm1,
    )


def train_one(params: dict, train_path: str, test_path: str) -> dict:
    """Train ONE model with `params`, log it to MLflow, and return its run id, model URI and metrics."""
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://mlflow:5000"))
    mlflow.set_experiment(EXPERIMENT_NAME)

    train, test = pd.read_csv(train_path), pd.read_csv(test_path)
    X_train, y_train = train[FEATURES], train[TARGET]
    X_test, y_test = test[FEATURES], test[TARGET]

    # e.g. "random_forest-n_estimators=200-max_depth=8": easy to read in the MLflow UI
    run_name = params["model"] + "-" + "-".join(f"{k}={v}" for k, v in params.items() if k != "model")

    with mlflow.start_run(run_name=run_name) as run:
        pipe = build_pipeline(params).fit(X_train, y_train)
        pred = pipe.predict(X_test)

        # TODO 1: compute the three metrics on the TEST set (in KSh):
        rmse = float(np.sqrt(mean_squared_error(y_test, pred))) #our primary metric
        mae  = float(mean_absolute_error(y_test, pred))
        r2   = float(r2_score(y_test, pred))
        # Wrap each in float() so they can be passed between Airflow tasks.
        metrics = {"rmse": rmse, "mae": mae, "r2": r2}

        # TODO 2: log the hyperparameters with mlflow.log_params(params)
        #         and also log n_train and n_test (the row counts).
        mlflow.log_params(params)
        mlflow.log_params({"n_train": len(train), "n_test": len(test)})

        # TODO 3: log the metrics dict with mlflow.log_metrics(...)
        mlflow.log_metrics(metrics)

        # TODO 4: log the trained pipeline as the run's model artifact:
        info = mlflow.sklearn.log_model(
             pipe, name="model",
             input_example=X_train.head(3),         # shows the expected input in the MLflow UI
             serialization_format="cloudpickle",    # our own model, so pickle is safe and simplest
        )

        print(f"{run_name}: {metrics}")
        return {"run_id": run.info.run_id, "model_uri": info.model_uri, **metrics}
