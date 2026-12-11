Here are the setup and run instructions for anyone cloning **`gabay-ai-engine`** fresh

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd gabay-ai-engine

```

### 2. Create & Activate a Virtual Environment

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate

```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1

```

### 3. Install Dependencies

```bash
pip install -r requirements.txt

```

### 4. Build the Model Artifacts

*(Skip this step if `models/program_embeddings.npy` and `models/facility_knn.joblib` are already committed to the repo. Note: The first run downloads the ~470 MB multilingual Sentence-BERT model.)*

```bash
python scripts/enrich_facilities.py
python scripts/add_facility_flags.py
python src/build_guide_embeddings.py
python src/build_facility_knn.py

```

### 5. Start the API Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

```

### 6. Verify It Works

* **Interactive Swagger Docs:** Open `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)` in your browser.
* **Health Check:** Open `[http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)` (if added).
* **Run Automated Tests:**
```bash
pytest -v

```

Start the API server before running the `curl` tests:

```bash
source .venv/bin/activate
python -m uvicorn app.main:app --reload --port 8000

```

---

## 1. Endpoints & Output Fields

### A. Ask GABAY (Semantic Program Recommender)

**`POST /api/v1/guide/ask`**

**Request Body:**

* `query` (`string`, required) — User's question in English, Filipino, or Taglish.
* `lang` (`"en"` | `"tl"`, default `"en"`) — Language for the returned reply, summary, and document checklist.
* `top_k` (`int`, 1–5, default `3`) — Number of top matching programs to return.
* `eligible_program_ids` (`list[string] | null`, optional) — Program IDs pre-filtered by Flutter's `program_matcher.dart`. If omitted or `null`, searches all 21 programs.

**Response Fields:**

| Field | Type | Description |
| --- | --- | --- |
| `reply` | `string` | Localized chat response naming the top program and office, or a safe fallback message if no match passes the threshold. |
| `matches` | `array[object]` | Ranked list of matching programs (`[]` if out-of-scope or no eligible match). |
| `matches[].id` | `string` | Unique program ID (e.g., `"batangas_ebd_health_card"`). |
| `matches[].name` | `string` | Official program name. |
| `matches[].score` | `float` | Cosine similarity score (`0.0` to `1.0`). |
| `matches[].summary` | `string` | Localized (`en`/`tl`) description of what the program covers. |
| `matches[].required_documents` | `array[string]` | Localized (`en`/`tl`) checklist of required documents. |
| `matches[].office_name` | `string` | Implementing office or facility name. |

---

### B. Nearest Facilities (Haversine KNN Spatial Finder)

**`POST /api/v1/facilities/nearest`**

**Request Body:**

* `lat` (`float`, required) — User's current latitude.
* `lon` (`float`, required) — User's current longitude.
* `amenity_type` (`string | null`, optional) — Filter by facility type (e.g., `"hospital"`, `"clinic"`, `"pharmacy"`). Omit or set `null` to return all types.
* `top_k` (`int`, default `5`) — Number of nearest facilities to return.

**Response Fields:**

| Field | Type | Description |
| --- | --- | --- |
| `facilities` | `array[object]` | Nearest facilities sorted ascending by distance. |
| `facilities[].name` | `string` | Facility name. |
| `facilities[].amenity` | `string` | Facility category (e.g., `"hospital"`, `"clinic"`, `"pharmacy"`). |
| `facilities[].distance_km` | `float` | Straight-line Haversine distance from the user's coordinates in kilometers. |
| `facilities[].lat` | `float` | Facility latitude (for map pins). |
| `facilities[].lon` | `float` | Facility longitude (for map pins). |
| `facilities[].address` | `string` | Facility address or area label. |

---

## 2. Runnable `curl` Tests

**Ask GABAY — English (Dialysis / Hospital Bill):**

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/guide/ask" \
  -H "Content-Type: application/json" \
  -d '{"query": "I need help paying for hemodialysis and hospital bills in Batangas City", "lang": "en", "top_k": 3}'

```

**Ask GABAY — Filipino / Taglish (Senior Citizen Check-up):**

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/guide/ask" \
  -H "Content-Type: application/json" \
  -d '{"query": "libreng check up sa mata at ngipin para sa senior citizen", "lang": "tl", "top_k": 2}'

```

**Ask GABAY — Out-of-Scope Fallback (expects `"matches": []`):**

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/guide/ask" \
  -H "Content-Type: application/json" \
  -d '{"query": "how to cook chicken adobo", "lang": "en", "top_k": 2}'

```

**Nearest Facilities — Hospitals Only (Batangas City Poblacion):**

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/facilities/nearest" \
  -H "Content-Type: application/json" \
  -d '{"lat": 13.7565, "lon": 121.0583, "amenity_type": "hospital", "top_k": 3}'

```

**Nearest Facilities — All Facility Types:**

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/facilities/nearest" \
  -H "Content-Type: application/json" \
  -d '{"lat": 13.7565, "lon": 121.0583, "top_k": 5}'

```
