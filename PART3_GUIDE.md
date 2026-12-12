# Part 3: split → train (3+ MLflow runs) → select best

**Goal:** extend `kenya_rent_pipeline` so one trigger trains **4 models with different hyperparameters**, logs each as an MLflow run (params, metrics, model), picks the lowest RMSE and registers it as `kenya-rent-model@champion`. That covers assignment instructions 1, 2 and 3.

Time needed: about 1 to 2 hours.

---

## The new pieces

```
validate ──► split ──► train [x4, one per hyperparameter set] ──► select_best
               │            │                                        │
   train.csv, test.csv,     each copy = 1 MLflow run:             lowest RMSE ->
   holdout.csv (5 rows      params, rmse/mae/r2, model            Model Registry
   for the FastAPI demo)                                          alias "champion"
```

**Dynamic task mapping (new Airflow idea):** instead of writing four train tasks, the DAG says

```python
results = train_task.partial(paths=paths).expand(hparams=PARAM_GRID)
```

Airflow creates **one copy of `train_task` per entry in `PARAM_GRID`**. `.partial()` holds what's the same for every copy (the file paths); `.expand()` gives each copy its own hyperparameters. `select_best_task` then receives the list of all four results. In the Grid view you'll see `train_task [4]`.

**The search space** lives in `src/config.py` as `PARAM_GRID`: two Random Forest and two Gradient Boosting settings. Add or change entries freely; each entry becomes one more run.

**Metric:** RMSE in KSh on the test set (lower is better), plus MAE and R² for context.

---

## Step 1: Add the files

| File | What to do |
|---|---|
| `src/config_additions.py` | Paste its contents at the **end** of your `src/config.py`, then delete this file |
| `src/split.py` | Add as is (complete) |
| `src/train.py` | Add, then **fill in 4 TODOs** (the MLflow logging) |
| `src/select_best.py` | Add, then **fill in 3 TODOs** (+1 optional) |
| `dags/kenya_rent_pipeline.py` | **Replace** your current one (complete, read the comments) |

Add these to `.gitignore` too:

```
data/train.csv
data/test.csv
```

Keep `data/holdout.csv` in Git: it holds the 5 "unseen" listings you'll send to FastAPI in Part 4.

## Step 2: Test split + one training run (before the DAG)

After filling in `train.py`:

```bash
docker compose exec airflow-worker python -c "
from src.config import PARAM_GRID
from src.split import split
from src.train import train_one
paths = split()
print(train_one(PARAM_GRID[0], paths['train'], paths['test']))
"
```

Expected: `train=1444 test=361 holdout=5` (roughly), then a dict with `run_id`, `model_uri`, `rmse` around 85,000 to 95,000 and `r2` around 0.5. Open MLflow: experiment **kenya-rent** now has one run with params, metrics and a model under Artifacts.

This test run stays in MLflow. That's fine, or select it and click Delete to keep the table tidy.

## Step 3: Run the full DAG

1. Fill in `select_best.py`.
2. In Airflow, open `kenya_rent_pipeline` (wait a minute after replacing the file) and **Trigger**.
3. Grid view: `ingest → clean → validate → split → train_task [4] → select_best_task`. Training takes 1 to 2 minutes.
4. Click `select_best_task` > **Logs**: a leaderboard of the four runs and `Best run ... registered as kenya-rent-model v1 @champion`.

## Step 4: Check MLflow and take the assignment screenshots

1. **Runs screenshot (required):** experiment **kenya-rent**. Use **Columns** to show `model`, `n_estimators`, `max_depth`, `learning_rate`, `rmse`, `mae`, `r2`. Sort by `rmse`. Four runs with params and metrics = deliverable 1.
2. **Best model screenshot (required):** **Model registry** > `kenya-rent-model`: version 1 with alias **@champion**. Also click the winning run (tag `champion = true`).
3. **Airflow screenshot (optional, recommended):** the Graph view of a fully green run.

What I got with the reference version: best was Gradient Boosting (300 trees, depth 3, learning rate 0.05) with **RMSE ≈ KSh 88,000, MAE ≈ 67,000, R² ≈ 0.52**. Your numbers will differ slightly because your rent range is 10k to 1.2M. An R² around 0.5 is reasonable here: the data has no floor size or bathrooms, and descriptions are cut off. Say that in your write-up.

## Step 5: Commit

```bash
git add . && git commit -m "Part 3: training, MLflow logging and model selection" && git push
```

---

## If something goes wrong

- **`cannot call expand() on task context variable 'params'`:** a task argument named `params` (reserved in Airflow). The DAG uses `hparams` for this reason; keep it.
- **`'NoneType' object has no attribute 'model_uri'`:** TODO 4 in `train.py` isn't filled in.
- **`KeyError: 'rmse'`:** the `metrics` dict in TODO 1 is empty or uses different key names.
- **MLflow 403 error:** the worker can't reach MLflow; check that the `mlflow` container is running (`docker compose ps`).

## Next: Part 4

FastAPI loads `models:/kenya-rent-model@champion`, exposes `POST /predict`, and you test it in Swagger UI with a listing from `holdout.csv`.
