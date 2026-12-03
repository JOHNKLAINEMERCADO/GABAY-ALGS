Here are the setup and run instructions for anyone cloning **`gabay-ai-engine`** fresh (you can paste this directly into your `README.md`):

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
python src/build_guide_embeddings.py
python src/build_facility_knn.py

```

### 5. Start the API Server

```bash
python -m uvicorn app.main:app --reload --port 8000

```

### 6. Verify It Works

* **Interactive Swagger Docs:** Open `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)` in your browser.
* **Health Check:** Open `[http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)` (if added).
* **Run Automated Tests:**
```bash
pytest -v

```