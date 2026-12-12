"""
kenya_rent_pipeline: the main DAG for the assignment.

ingest -> clean -> validate -> split -> train (one mapped task per hyperparameter set) -> select_best

Each task is a thin wrapper that calls a function in src/. The real logic
lives in src/ so you can also run and test it outside Airflow.
Tasks pass small values (file paths, run ids) to each other, not DataFrames.
"""
from datetime import datetime

from airflow.sdk import dag, task

from src.config import PARAM_GRID   # just a list of dicts, cheap to import


@dag(
    dag_id="kenya_rent_pipeline",
    schedule=None,                  # run on demand with the Trigger button
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["kenya-rent"],
    doc_md=__doc__,
)
def kenya_rent_pipeline():

    @task
    def ingest_task() -> str:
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

    @task
    def split_task(clean_path: str) -> dict:
        from src.split import split
        return split(clean_path=clean_path)

    @task
    def train_task(hparams: dict, paths: dict) -> dict:
        from src.train import train_one
        return train_one(hparams, paths["train"], paths["test"])

    @task
    def select_best_task(results: list) -> dict:
        from src.select_best import select_best
        return select_best(list(results))

    paths = split_task(validate_task(clean_task(ingest_task())))

    # Dynamic task mapping: Airflow creates one train_task per entry in PARAM_GRID.
    # .partial() fixes the arguments that are the same for every copy,
    # .expand() gives each copy its own hyperparameters.
    # (The argument is called hparams because "params" is a reserved name in Airflow.)
    results = train_task.partial(paths=paths).expand(hparams=PARAM_GRID)

    select_best_task(results)


kenya_rent_pipeline()
