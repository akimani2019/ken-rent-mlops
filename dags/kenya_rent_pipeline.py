"""
kenya_rent_pipeline: the main DAG for the assignment.

Part 2 (now):   ingest -> clean -> validate
Part 3 (next):  ... -> split -> train (3+ runs) -> select_best

Each task is a thin wrapper that calls a function in src/. The real logic
lives in src/ so you can also run and test it outside Airflow.
Tasks pass file paths (small strings) to each other, not DataFrames.
"""
from datetime import datetime

from airflow.sdk import dag, task


@dag(
    dag_id="kenya_rent_pipeline",
    schedule=None,                  # run on demand with the Trigger button
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["kenya-rent"],
    doc_md=__doc__,                 # shows the docstring above on the DAG's page
)
def kenya_rent_pipeline():

    @task
    def ingest_task() -> str:
        # Imports go inside the task so the scheduler can read this file quickly.
        from src.ingest import ingest
        return ingest()

    @task
    def clean_task(raw_path: str) -> str:
        from src.clean import clean
        return clean(raw_path=raw_path)

    @task
    def validate_task(clean_path: str) -> str:
        from src.validate import validate
        return validate(clean_path=clean_path)

    # Passing one task's output into the next creates the arrows:
    # ingest_task -> clean_task -> validate_task
    validate_task(clean_task(ingest_task()))


kenya_rent_pipeline()
