# Part 1: Get Airflow and MLflow running (with a test DAG)

**Goal of this part:** by the end, Airflow and MLflow run on your Windows 10 machine in Docker, and a tiny test pipeline runs successfully and logs a run to MLflow. No ML yet. We add the real tasks in Part 2.

Time needed: about 1 hour, mostly waiting for downloads.

---

## Airflow in 5 minutes

| Word | What it means | In our project |
|---|---|---|
| **DAG** | A pipeline: a set of tasks plus the order they run in. Written as a Python file in the `dags/` folder. | `kenya_rent_pipeline` (Part 2). Today: `hello_pipeline`. |
| **Task** | One step of the pipeline, usually a Python function marked with `@task`. | ingest, clean, validate, split, train, select |
| **Dependency** | "Run B only after A succeeds." Written by passing A's result into B: `b(a())`. | clean runs after ingest, and so on |
| **Scheduler** | The part of Airflow that decides which task is ready to run next. | runs in its own container |
| **Worker** | The part that actually executes your task code. | runs in its own container |
| **API server / UI** | The web page at http://localhost:8080 where you trigger runs and read logs. | where you take your screenshots |
| **XCom** | How tasks pass *small* values to each other (a file path, a run id). Big data goes in files, not XCom. | tasks pass CSV paths |

Why tasks pass **file paths** rather than DataFrames: each task can run in a separate process, so the clean task writes `data/clean.csv` and returns that path to the validate task.

**MLflow** is separate from Airflow. It's a tracking server (UI at http://localhost:5000) that stores each training run's parameters, metrics and model, plus a registry where we mark the best model. Airflow tasks talk to it over the network at `http://mlflow:5000`.

---

## What's in the project folder

```
kenya-rent-mlops/
├── docker-compose.yaml   # starts Airflow (7 containers) + MLflow. Official Airflow 3.4.1 file; our changes are marked ADDED / CHANGED
├── Dockerfile            # Airflow image + mlflow, scikit-learn, xgboost, pandera
├── requirements.txt      # the extra libraries the Dockerfile installs
├── .env                  # AIRFLOW_UID=50000 (needed by Airflow on Windows)
├── dags/
│   └── hello_pipeline.py # the test DAG for today
├── src/                  # our pipeline code goes here in Part 2 (clean.py, validate.py, train.py ...)
├── data/                 # houses-for-rent.json + area_county_lookup.csv
├── api/                  # the FastAPI app, in Part 4
└── notebooks/
    └── 01_data_review.ipynb
```

Docker Compose mounts `dags/`, `src/` and `data/` into the Airflow containers, so when you edit a file on Windows the containers see it straight away.

---

## Before you start (Windows 10 machine)

1. **Docker Desktop is running** with the WSL 2 backend. Open Docker Desktop > Settings > Resources and give it **at least 4 GB of memory, ideally 8 GB**. Airflow with too little memory keeps restarting.
2. About **10 GB of free disk**.
3. **Git** installed (for pushing to GitHub at the end).

---

## Step 1: Put the folder in place

Unzip `kenya-rent-mlops.zip` to a short path without spaces, e.g. `C:\projects\kenya-rent-mlops`. Then open **PowerShell** there:

```powershell
cd C:\projects\kenya-rent-mlops
```

## Step 2: Build the Airflow image (5 to 10 minutes, once)

```powershell
docker compose build
```

This downloads the official Airflow 3.4.1 image and installs our libraries into it. You only redo this when `requirements.txt` changes.

## Step 3: Initialise Airflow (once)

```powershell
docker compose up airflow-init
```

Wait until you see `airflow-init-1 exited with code 0`. This creates Airflow's database and the login **airflow / airflow**. A warning about AIRFLOW_UID on Windows is harmless.

## Step 4: Start everything

```powershell
docker compose up -d
docker compose ps
```

`-d` runs it in the background. Run `docker compose ps` every 30 seconds or so until the Airflow services show **(healthy)**. This takes 1 to 3 minutes.

## Step 5: Open the two UIs

- **Airflow:** http://localhost:8080, log in with `airflow` / `airflow`
- **MLflow:** http://localhost:5000

## Step 6: Run the test DAG

1. In Airflow, open **Dags**. You should see `hello_pipeline`. If not, wait a minute: Airflow scans the `dags/` folder periodically.
2. Click the **toggle** next to it to unpause it (new DAGs start paused).
3. Click **Trigger** (the play button) and confirm.
4. Open the DAG and look at the **Grid** view: two boxes, `say_hello` then `log_to_mlflow`, turning green.
5. Click a green box > **Logs** and find `Hello from Airflow!`.

## Step 7: Check MLflow

Refresh http://localhost:5000. You should see an experiment called **smoke-test** with one run, `hello-from-airflow`, with parameter `message = hello` and metric `it_works = 1`.

**If you see that run, your whole stack works:** Airflow ran your code, and your code talked to MLflow. That's the hard part of the setup done.

---

## Everyday commands

| What | Command |
|---|---|
| Start | `docker compose up -d` |
| Stop (keeps your runs and history) | `docker compose down` |
| See what's running | `docker compose ps` |
| Read a service's logs | `docker compose logs airflow-scheduler --tail 50` |
| Rebuild after changing requirements.txt | `docker compose build` then `docker compose up -d` |
| Wipe Airflow's database and start fresh | `docker compose down -v` (MLflow runs in `mlflow/` are kept) |

## If something goes wrong

- **DAG doesn't appear:** look for a red "Import errors" banner on the Dags page. It shows the Python error in your DAG file.
- **"Port is already allocated":** something else uses port 8080 or 5000. Stop it, or change the left-hand number in `ports:` in docker-compose.yaml, e.g. `"8081:8080"`.
- **Containers keep restarting:** usually not enough memory. Raise it in Docker Desktop.
- **Task fails with `ModuleNotFoundError`:** the library isn't in `requirements.txt`. Add it, then rebuild.
- **MLflow task fails with 403:** the MLflow hostname isn't allowed. Keep `--allowed-hosts` exactly as it is in docker-compose.yaml.

---

## Step 8: Put it on GitHub

Create an empty **public** repo on GitHub called `kenya-rent-mlops` (no README), then:

```powershell
git init
git add .
git commit -m "Airflow + MLflow setup with test DAG"
git branch -M main
git remote add origin https://github.com/<your-username>/kenya-rent-mlops.git
git push -u origin main
```

`.gitignore` already keeps logs and MLflow's database out of the repo.

---

## Option B: run it in GitHub Codespaces (for machines with less than 8 GB RAM)

Codespaces is a Linux machine in the cloud with Docker already installed, opened in your browser. The same project runs there unchanged.

1. Push the project to GitHub first (Step 8 above).
2. On the repo page click **Code > Codespaces > ... > New with options**, choose machine type **4-core** (16 GB RAM), and click **Create codespace**. A VS Code window opens in your browser.
3. In its terminal (bottom panel) run:
   ```bash
   echo "AIRFLOW_UID=$(id -u)" > .env
   docker compose build
   docker compose up airflow-init
   docker compose up -d
   docker compose ps
   ```
4. Open the **Ports** tab next to the terminal. Click the globe icon next to port **8080** for Airflow and **5000** for MLflow.
5. Continue from Step 6 above.
6. When you finish for the day, **stop the codespace** (Codespaces menu bottom-left > Stop Current Codespace) so it doesn't use up your free hours. Your files and containers' data in the codespace are kept until you delete it.
7. Commit and push your code from the codespace terminal as you go: `git add . && git commit -m "..." && git push`.

---

## Next: Part 2

Once Step 7 works, tell me. In Part 2 you'll move the notebook's functions into `src/clean.py` and `src/validate.py`, and write the first real DAG with `ingest -> clean -> validate`.
