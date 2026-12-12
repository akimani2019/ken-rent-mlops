# Part 5: a permanent public URL on Hugging Face

**Goal:** the `/predict` API running on a free Hugging Face Space at a fixed address like
`https://<your-hf-username>-kenya-rent-api.hf.space/docs` that works even when your codespace is stopped.

**What moves and what stays:** only the prediction API goes to Hugging Face. Airflow and MLflow stay in Codespaces. MLflow isn't running on Hugging Face, so we **export** the champion model from MLflow into one file (`model.joblib`) and ship it with the app.

```
Codespaces (training)                                     Hugging Face Space (serving)
Airflow DAG -> MLflow registry @champion --export--> model.joblib + app.py --> https://...hf.space/predict
```

Time needed: about 30 to 45 minutes, including about 5 minutes of Hugging Face building the app.

---

## Step 1: Add the files to your project (in the codespace)

From the zip, copy into your project:

```
api/export_model.py          <- exports the champion model to a file
api/hf_space/app.py          <- the API, loading model.joblib instead of asking MLflow
api/hf_space/Dockerfile      <- how Hugging Face builds and starts it (port 7860)
api/hf_space/README.md       <- the Space's settings (sdk: docker) and description
api/hf_space/requirements.txt
```

`app.py` is your `api/main.py` with one change: the startup code loads `model.joblib` and `model_info.json` instead of calling MLflow. The `/predict` request and response are identical. `/health` now also shows the model's MLflow run id and test metrics.

## Step 2: Export the champion model

Make sure the stack is running (`docker compose ps`), then run this in the codespace terminal:

```bash
docker compose exec -u "$(id -u):0" api python -m api.export_model
```

(`-u "$(id -u):0"` runs it as your codespace user so it is allowed to write into your project folder.)

Expected output:

```
Exported kenya-rent-model v1 -> /opt/airflow/api/hf_space/model.joblib
Put these exact versions in hf_space/requirements.txt:
  scikit-learn==1.10.0
  numpy==2.5.5
  pandas==3.1.2
```

**Check those three versions against `api/hf_space/requirements.txt`.** If any number differs, change the file to match. A model saved with one scikit-learn version may not load with another.

You now have two new files in `api/hf_space/`: `model.joblib` (about 0.6 MB) and `model_info.json`. Open `model_info.json`: it records exactly which MLflow run and metrics this model came from.

## Step 3: Create a Hugging Face account

1. Go to **https://huggingface.co/join** and sign up. Pick your username carefully: it becomes part of your API's address.
2. Confirm your email address. Hugging Face won't let you create a Space until you do.

## Step 4: Create the Space

1. Go to **https://huggingface.co/new-space**.
2. Fill in:
   - **Space name:** `kenya-rent-api`
   - **License:** leave empty or pick MIT
   - **Select the Space SDK:** **Docker**, then template **Blank**
   - **Space hardware:** **CPU basic (free)**
   - **Visibility:** **Public** (so your lecturer can open it)
3. Click **Create Space**.

## Step 5: Upload the 6 files

1. In the codespace Explorer, open `api/hf_space/`. Right-click each file and choose **Download**. Save all six into one folder on your computer:
   `app.py`, `Dockerfile`, `README.md`, `requirements.txt`, `model.joblib`, `model_info.json`
2. On your Space page, open the **Files** tab, then **+ Contribute → Upload files**.
3. Drag in all six files. Your `README.md` replaces the default one, which is what you want.
4. Click **Commit changes to main**.

No token or command line is needed for this route.

## Step 6: Wait for the build, then test

1. Open the **App** tab. The status badge goes **Building → Running**, usually in 2 to 5 minutes. Click **Logs** to watch. The last lines should include
   `Loaded kenya-rent-model v1 ...` and `Uvicorn running on http://0.0.0.0:7860`.
2. The App tab shows a plain page. Open the docs directly instead:
   **`https://<your-hf-username>-kenya-rent-api.hf.space/docs`**
   (If your username has capitals or dots, the exact address is shown under **⋮ → Embed this Space → Direct URL**.)
3. **GET /health → Try it out → Execute:** shows the version, run id and test metrics.
4. **POST /predict:** paste a holdout listing exactly as in Part 4 and **Execute**.

Your public endpoint for deliverable 3 is now:
**`POST https://<your-hf-username>-kenya-rent-api.hf.space/predict`**

You can also list the local one (`POST http://127.0.0.1:8000/predict`) and say the Space is the hosted copy of the same model.

## Step 7: Commit the Space files to GitHub too

So the repo shows the full story (train → register → export → deploy):

```bash
git add api/export_model.py api/hf_space
git commit -m "Part 5: Hugging Face Space deployment"
git push
```

---

## Good to know

- **The Space sleeps after about 48 hours with no visitors** on the free tier. The first visit wakes it, which takes up to a minute. Open it shortly before your demo or before you submit.
- **If you retrain and a new champion is picked:** re-run Step 2, then upload the new `model.joblib` and `model_info.json` to the Space. It rebuilds by itself.
- **Build failed?** Open **Logs**. The most common causes are a typo in `requirements.txt` or a version mismatch from Step 2. Paste the last lines of the log to me.
- **`Permission denied` in Step 2:** you left out the `-u "$(id -u):0"` part.
