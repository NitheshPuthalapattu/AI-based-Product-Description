# API Reference — Auto Product Description Generator

Base URL: `http://localhost:8000`

Interactive docs (Swagger UI): http://localhost:8000/docs

---

## GET /health

Check if the API and Ollama backend are reachable.

**Response:**
```json
{
  "status": "ok",
  "ollama_reachable": true,
  "message": "Ollama reachable. Available models: ['llama3']"
}
```

---

## POST /api/generateDescription

Generate an SEO-optimised product description.

**Request body:**
```json
{
  "name": "Smartphone X200",
  "features": "6.5-inch OLED display, 108MP camera, 5G, 128GB storage",
  "audience": "photography enthusiasts and tech-savvy users",
  "tone": "formal",
  "max_tokens": 350
}
```

| Field | Type | Required | Constraints | Description |
|-------|------|----------|-------------|-------------|
| name | string | ✅ | 2–120 chars | Product name |
| features | string | ✅ | 5–1000 chars | Key features (comma-separated or prose) |
| audience | string | ✅ | 3–300 chars | Target audience description |
| tone | string | ❌ | `formal` or `casual` | Writing tone (default: `formal`) |
| max_tokens | integer | ❌ | 80–800 | Token budget (default: 350) |

**Response:**
```json
{
  "product_name": "Smartphone X200",
  "tone": "formal",
  "description": "The Smartphone X200 redefines mobile photography...",
  "word_count": 87,
  "model_used": "llama3"
}
```

**Error responses:**

| Status | Cause |
|--------|-------|
| 422 | Validation error (missing/invalid fields) |
| 500 | LLM service error (Ollama not running, model issue) |

---

## Python example

```python
import httpx

payload = {
    "name": "Ergonomic Office Chair",
    "features": "Lumbar support, mesh back, adjustable armrests, 5-year warranty",
    "audience": "remote workers and office professionals",
    "tone": "casual",
    "max_tokens": 300,
}

response = httpx.post("http://localhost:8000/api/generateDescription", json=payload)
data = response.json()
print(data["description"])
```

---

## cURL example

```bash
curl -X POST http://localhost:8000/api/generateDescription \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Ergonomic Office Chair",
    "features": "Lumbar support, mesh back, adjustable armrests",
    "audience": "office workers",
    "tone": "formal"
  }'
```

---

## Configuration (llm_service.py)

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `DEFAULT_MODEL` | `llama3` | Model to use (must be pulled via `ollama pull`) |
| `REQUEST_TIMEOUT` | `120.0` | Seconds to wait for LLM response |

To switch models, edit `backend/services/llm_service.py`:
```python
DEFAULT_MODEL = "mistral"   # or "phi3", "gemma2", etc.
```
