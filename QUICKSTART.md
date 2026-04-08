# QUICKSTART — Auto Product Description Generator

Get up and running in 15 minutes.

---

## Prerequisites

- Python 3.8+
- [Ollama](https://ollama.com) installed locally
- An Excel file with your product data (or use the sample)

---

## Step 1 — Install Ollama & pull a model

```bash
# Install Ollama from https://ollama.com
# Then pull a model (llama3 recommended):
ollama pull llama3

# Verify it works:
ollama run llama3 "Say hello"
```

---

## Step 2 — Install Python dependencies

```bash
# Clone the repo (or open the project folder)
cd Auto_Product_Description_Gen

# Install backend dependencies
cd backend
pip install -r requirements.txt

# Install batch-processor dependencies (from project root)
cd ..
pip install pandas openpyxl httpx tqdm
```

---

## Step 3 — Start the backend

```bash
cd backend
python run.py
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

Test it in your browser: http://localhost:8000/health

---

## Step 4 — Open the frontend (optional, for manual use)

Open `frontend/index.html` in your browser. Fill in the form and click **Generate Description**.

---

## Step 5 — Batch generate from Excel

```bash
# Back in the project root:

# 1. Create a sample input file to test with:
python create_sample_input.py

# 2. Run the batch generator:
python generate_descriptions.py
```

Output files will appear in the project root:
- `Output_Descriptions.xlsx` — all results
- `Output_Descriptions_ready_to_publish.xlsx` — clean descriptions
- `Output_Descriptions_needs_review.xlsx` — flagged descriptions

---

## Step 6 — Use your own product data

Edit the `INPUT_FILE` path at the top of `generate_descriptions.py`:

```python
INPUT_FILE = "C:/path/to/your/products.xlsx"
```

Your Excel file needs at minimum:

| name | features | audience |
|------|----------|----------|
| Product A | Feature 1, Feature 2 | Target group |

The `audience` column is optional (defaults to "general consumers").

---

## Multilingual Generation

To generate in a non-English language, edit `generate_descriptions.py`:

```python
TRANSLATION_LANGUAGE = "Dutch"   # or "German", "French", "Italian", "Spanish", "Polish"
```

Then run:
```bash
python generate_descriptions.py
```

---

## Run tests

```bash
cd backend
pytest tests/ -v
```

---

## Swagger UI

With the backend running, visit: http://localhost:8000/docs

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `Cannot connect to Ollama` | Run `ollama serve` in a separate terminal |
| `Cannot reach API` | Make sure backend is running: `python run.py` |
| Input file not found | Check `INPUT_FILE` path in `generate_descriptions.py` |
| Empty descriptions | Try a different Ollama model: change `DEFAULT_MODEL` in `llm_service.py` |
| High English leak | Lower `ENGLISH_LEAK_THRESHOLD` to 20 in `generate_descriptions.py` |
