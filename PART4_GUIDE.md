# Part 4: serve the best model with FastAPI

**Goal:** a FastAPI app that loads `models:/kenya-rent-model@champion` from MLflow and exposes `POST /predict`. You then send it a listing from `data/holdout.csv` (never seen in training or testing) through Swagger UI. That covers assignment instruction 4 and deliverables 1c and 3.

Time needed: about 45 minutes.

---

## How it works

```
Swagger UI (browser)  ──POST /predict {beds, type, area, county, flags}──►  FastAPI (api service, port 8000)
                                                                              │ at startup:
                                                                              │ load models:/kenya-rent-model@champion
                                                                              ▼
                                                                           MLflow registry
```

- The model is loaded **once at startup**, not per request.
- The model was trained on the whole pipeline (one-hot encoding + model + log transform), so the API passes it the **same raw columns** as `clean.csv`. No preprocessing code is duplicated.
- The request accepts `true`/`false` for amenities, which is friendlier. The API converts them to 0/1 and computes `amenity_count` itself.
- **Pydantic** validates input: e.g. `beds` must be 1 to 15 and `type` one of the six types. Bad input gets a clear 422 error instead of a crash.
- The API runs in the same Docker image as Airflow, so its scikit-learn version is exactly the one used for training.

---

## Step 1: Add the files

1. Copy `api/main.py` and `api/__init__.py` into an `api/` folder at the top of your project.
2. Open `compose_api_service.yaml`, and paste the `api:` block into `docker-compose.yaml` under `services:`, right after the `mlflow:` service. Indentation matters in YAML: `api:` must line up with `mlflow:`.
3. Add these two lines to `requirements.txt` so graders can see what the API needs. They're already inside the Airflow image, so **no rebuild is needed**:
   ```
   fastapi
   uvicorn
   ```

## Step 2: Fill in the 4 TODOs in `api/main.py`

All four are one-liners with the code in the hint. Read the comments around them: they explain what FastAPI is doing.

## Step 3: Start the API

```bash
docker compose up -d api
docker compose logs api --tail 20
```

The logs should end with something like:

```
Loaded kenya-rent-model v1 (run ...)
Uvicorn running on http://0.0.0.0:8000
```

If you change `main.py` later, restart it with `docker compose restart api`. Do the same after a new DAG run picks a new champion.

## Step 4: Test in Swagger UI (assignment screenshot)

1. In the codespace **Ports** tab, open port **8000** and add `/docs` to the end of the address.
2. Click **GET /health** > Try it out > Execute. It should return `"status": "ok"` and the model version.
3. Pick a row from `data/holdout.csv`, e.g.
   `4,House,Dagoretti Road,Karen,Nairobi,0,0,0,0,0,0,1,1,300000.0`
4. Click **POST /predict** > **Try it out**, and replace the example body with that listing (1 → `true`, 0 → `false`; leave out `estate`, `amenity_count` and `price_ksh`):
   ```json
   {
     "beds": 4, "type": "House", "area": "Karen", "county": "Nairobi",
     "has_pool": false, "has_dsq": false, "furnished": false, "all_ensuite": false,
     "gated": false, "premium_words": false, "has_garden": true
   }
   ```
5. **Execute.** The response looks like `{"predicted_rent_ksh": 273700.0, "model_name": "kenya-rent-model", "model_version": "1"}`. Compare it with the real rent in `holdout.csv`.
6. **Screenshot** the request body and the response together. That's deliverable 1c.

Your **API endpoint for deliverable 3** is: `POST http://127.0.0.1:8000/predict`.
(In Codespaces the browser address is different, but inside the project the endpoint is port 8000, path `/predict`.)

Try a few holdout rows. It's good material for the video: show the prediction next to the real rent.

## Step 5: Commit

```bash
git add . && git commit -m "Part 4: FastAPI prediction service" && git push
```

---

## If something goes wrong

- **API keeps restarting / logs show `RESOURCE_DOES_NOT_EXIST ... alias champion`:** no champion yet. Run the DAG once, then `docker compose restart api`.
- **`'NoneType' object has no attribute 'predict'`:** TODO 1 isn't filled in.
- **422 Unprocessable Entity:** the request body doesn't match the schema. The response says which field.
- **Port 8000 not in the Ports tab:** click **Forward a Port** and type 8000.

## What's left after this

The pipeline is complete. The remaining deliverables are the write-up document (screenshots), the public repo link, the endpoint URL and the demo video. Tell me when you want help with the write-up or a script for the video.
