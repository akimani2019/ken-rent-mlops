"""
A tiny test DAG to prove the setup works.

It has two tasks:
  say_hello  ->  log_to_mlflow
The arrow means log_to_mlflow only runs after say_hello succeeds,
and it receives say_hello's return value.
"""
from datetime import datetime

from airflow.sdk import dag, task


@dag(
    schedule=None,                       # no timetable: we trigger it by hand from the UI
    start_date=datetime(2026, 12, 1),
    catchup=False,                       # don't try to "back-fill" past dates
    tags=["test"],
)
def hello_pipeline():

    @task
    def say_hello() -> str:
        # print() output appears in the task's Logs tab in the Airflow UI
        print("Hello from Airflow!")
        return "hello"

    @task
    def log_to_mlflow(message: str) -> None:
        import os
        import mlflow

        # MLFLOW_TRACKING_URI is set in docker-compose.yaml -> http://mlflow:5000
        mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
        mlflow.set_experiment("smoke-test")
        with mlflow.start_run(run_name="hello-from-airflow"):
            mlflow.log_param("message", message)
            mlflow.log_metric("it_works", 1)
        print("Logged a run to MLflow")

    # Calling the tasks like functions is what creates the dependency arrow.
    log_to_mlflow(say_hello())


hello_pipeline()
