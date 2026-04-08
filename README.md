# Auto Product Description Generator

An AI-powered FastAPI application that generates SEO-optimised, high-converting e-commerce copy from product specs, Amazon URLs, or product images. The backend uses local Ollama for text generation and supports image-to-copy using xAI Vision with an automatic free-tier local Ollama vision fallback.

---

## Table of Contents

1. [Features](#features)
2. [System Architecture](#system-architecture)
3. [Project Structure](#project-structure)
4. [Prerequisites](#prerequisites)
5. [Installation](#installation)
6. [Configuration](#configuration)
7. [Running the Application](#running-the-application)
8. [API Endpoints](#api-endpoints)
9. [Usage Guide](#usage-guide)
10. [Tech Stack](#tech-stack)
11. [Development](#development)

---

## Features

- **Manual Entry** — Input product name, features, tone, audience, keywords, and CTA to generate structured descriptions via a local Ollama LLM.
- **URL Extractor** — Paste an Amazon or Flipkart product URL; the app scrapes the page and auto-fills the form.
- **Image → Copy** — Upload a product image or provide an image URL. The app tries xAI Vision first, then falls back to local Ollama vision for free-tier usage.
- **Tone control** — Four tones available: Friendly, Premium, Minimalist, Youthful.
- **SEO keyword embedding** — Optionally specify a primary keyword; it is placed in the title and first sentence of the description.
- **Structured output** — Every generation returns clearly parsed fields (title, short description, bullets, social proof, CTA) displayed as separate UI sections.
- **Graceful fallback** — If the vision API is unavailable, the app returns a helpful fallback payload and redirects the user to Manual Entry.

---

## System Architecture

```
┌─────────────────────────────────────────────────────┐
│              Browser  (frontend/index.html)          │
│   Manual Entry tab · URL Extractor tab · Image tab   │
└──────────────┬──────────────┬───────────────────────┘
               │  HTTP/REST   │
┌──────────────▼──────────────▼───────────────────────┐
│           FastAPI  (backend/app.py)                  │
│  CORS middleware · StaticFiles · .env loader         │
└────────┬───────────────┬─────────────────┬───────────┘
         │               │                 │
┌────────▼──────┐ ┌──────▼──────┐ ┌────────▼──────────┐
│ routes/       │ │ routes/     │ │ routes/            │
│ health.py     │ │ description │ │ vision.py          │
│ GET /health   │ │ .py         │ │ POST /describeImage│
└───────────────┘ │ POST /api/  │ │ POST /describeImage│
                  │ generate-  │ │ FromURL            │
                  │ Description │ └────────┬───────────┘
                  └──────┬──────┘          │
                         │                 │
               ┌─────────▼──────┐ ┌────────▼──────────┐
               │ Ollama service │ │ vision_service.py │
               │ httpx async    │ │ xAI + Ollama      │
               │ prompt builder │ │ base64 / URL input│
               └─────────┬──────┘ └────────┬───────────┘
                         │                 │
               ┌─────────▼──────┐ ┌────────▼───────────┐
               │ Ollama (local) │ │  xAI API            │
               │ localhost:11434│ │  api.x.ai/v1        │
               │ llama3 / llava │ │  vision model       │
               └────────────────┘ └────────────────────┘
```

**Data flow for Image → Copy:**
1. User uploads image or provides URL in the browser.
2. FastAPI routes the request to `routes/vision.py`.
3. `vision_service.py` builds a structured prompt and attempts xAI Vision first.
4. If xAI is unavailable, it automatically falls back to local Ollama vision (`OLLAMA_VISION_MODEL`, default `llava:latest`).
5. `_parse_vision_response()` extracts TITLE, SHORT DESCRIPTION, BULLETS, SOCIAL PROOF, and CTA from model output.
6. API returns structured JSON (`vision_available` true/false), and the frontend renders cards or a friendly fallback notice.

**Data flow for Manual Entry / URL:**
1. User fills product specs in Manual tab, or extracts details from URL in URL tab.
2. URL flow calls `/extract`, scrapes fields (name, features, ratings, etc.), and auto-fills the form.
3. Manual flow calls `/api/generateDescription` with validated payload.
4. Backend sends prompt to local Ollama text model (`llama3` by default).
5. Response is returned as structured JSON and shown in the output panel.

---

## Project Structure

```
Auto_Product_Description_Gen/
├── backend/
│   ├── app.py                    # FastAPI app, CORS, route registration
│   ├── run.py                    # Uvicorn entry point
│   ├── requirements.txt          # Python dependencies
│   ├── routes/
│   │   ├── health.py             # GET /health
│   │   ├── description.py        # POST /api/generateDescription
│   │   └── vision.py             # POST /api/describeImage, /api/describeImageFromURL
│   └── services/
│       └── vision_service.py     # xAI vision + local Ollama fallback logic
├── frontend/
│   └── index.html                # Single-page UI (Manual Entry, URL, Image → Copy tabs)
└── README.md
```

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.10+ | Tested on 3.14 |
| Ollama | Latest | For the Manual Entry / URL tabs |
| xAI API key | Optional | Used by Image → Copy when available |
| llama3 model | — | `ollama pull llama3` |
| llava model | — | `ollama pull llava:latest` for free local vision |

---

## Installation

**Step 1 — Clone or open the project folder:**

```bash
cd "C:\Users\HP\OneDrive\Desktop\Auto_Product_Description_Gen"
```

**Step 2 — Create and activate a virtual environment:**

```bash
python -m venv backend/venv

# Windows CMD
backend\venv\Scripts\activate

# Windows PowerShell
backend\venv\Scripts\Activate.ps1
```

**Step 3 — Install dependencies:**

```bash
cd backend
pip install -r requirements.txt
```

**Step 4 — Pull the Ollama model (for Manual Entry / URL tabs):**

```bash
ollama pull llama3
```

---

## Configuration

Create a `.env` file in the **project root** (next to the `backend/` and `frontend/` folders):

```env
# Optional: enables xAI image generation path
XAI_API_KEY=xai-your-key-here

# Optional: override xAI vision model
XAI_VISION_MODEL=grok-2-vision-latest

# Free-tier local vision fallback model
OLLAMA_VISION_MODEL=llava:latest
```

Alternatively, set it in your terminal session:

```bash
# Windows CMD
set XAI_API_KEY=xai-your-key-here

# Windows PowerShell
$env:XAI_API_KEY="xai-your-key-here"
```

Get your xAI API key from: **https://console.x.ai**

---

## Running the Application

**Step 1 — Start Ollama** (required):

```bash
ollama serve
ollama pull llama3
ollama pull llava:latest
```

**Step 2 — Start the FastAPI server** (in a separate terminal):

```bash
cd backend
venv\Scripts\activate
python run.py
```

Or with uvicorn directly:

```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

**Step 3 — Open the app:**

Navigate to [http://localhost:8000](http://localhost:8000)

The FastAPI server serves `frontend/index.html` from the root path.

---

## API Endpoints

### 1) Health check

```
GET /health
```
Response:
```json
{
  "status": "ok",
  "ollama_reachable": true,
  "message": "Ollama reachable ..."
}
```

### 2) Generate description from specs

```
POST /api/generateDescription
Content-Type: application/json
```

Request:
```json
{
  "name": "Smart AI Study Planner",
  "features": "AI timetable, smart reminders, cloud sync",
  "audience": "college students",
  "tone": "formal",
  "max_tokens": 300
}
```
Response:
```json
{
  "product_name": "Smart AI Study Planner",
  "tone": "formal",
  "description": "...",
  "word_count": 132,
  "model_used": "llama3"
}
```

### 3) Scrape product from URL

```
POST /extract
Content-Type: application/json
{ "url": "https://www.amazon.in/..." }
```

Response:
```json
{
  "name": "...",
  "features": ["...", "..."],
  "price": 613.0,
  "ratings": 4.4,
  "reviews": "...",
  "seller": "...",
  "category": "...",
  "audience": "general consumers"
}
```

### 4) Generate copy from image upload

```
POST /api/describeImage
Content-Type: multipart/form-data
```

Form fields:
- `image` — JPEG, PNG, GIF, or WebP file (max 5 MB)
- `tone` — `friendly` | `premium` | `minimalist` | `youthful`
- `primary_keyword` — optional SEO keyword

Response:
```json
{
  "title": "...",
  "short_description": "...",
  "bullets": ["...", "..."],
  "social_proof": "...",
  "cta": "...",
  "tone": "friendly",
  "primary_keyword": null,
  "model_used": "grok-2-vision-latest",
  "vision_available": true
}
```

### 5) Generate copy from image URL

```
POST /api/describeImageFromURL
Content-Type: application/json
{
  "url": "https://example.com/product.jpg",
  "tone": "premium",
  "primary_keyword": "wireless earbuds"
}
```

Same response shape as the upload endpoint.

### Interactive API docs

FastAPI's auto-generated Swagger UI is available at:
[http://localhost:8000/docs](http://localhost:8000/docs)

---

## Usage Guide

### Manual Entry tab
1. Fill in product name, feature bullets, price, seller, category, target audience, tone, keywords, and CTA.
2. Click **Generate Description**.
3. The generated text appears in the result panel below.

### URL Extractor tab
1. Paste a full Amazon or Flipkart product page URL (not a search results page).
2. Click **Extract Details** — the form auto-fills with scraped data.
3. Adjust any fields if needed, then click **Generate Description**.

### Image → Copy tab
1. Either drag-and-drop a product image onto the upload zone, or paste a public image URL.
2. Select a tone and optionally enter a primary SEO keyword.
3. Click **Generate** — the app sends the image to Grok Vision and returns a full copy package.
4. Copy individual sections (title, bullets, etc.) with the copy buttons.

---

## Tech Stack

| Library / Tool | Why it is used |
|---|---|
| FastAPI | Backend API framework with validation and OpenAPI docs |
| Uvicorn | ASGI server to run FastAPI |
| Pydantic v2 | Request/response schema validation |
| httpx | Async HTTP calls to Ollama and external URLs |
| BeautifulSoup4 | Product page parsing in `/extract` |
| openai SDK | xAI OpenAI-compatible API client |
| python-dotenv | Load `.env` values at startup |
| Ollama | Local free LLM runtime |
| llama3 | Local text generation model |
| llava:latest | Local vision model fallback (free tier) |
| pytest | Unit test runner |
| pytest-asyncio | Async endpoint/service test support |
| Vanilla HTML/CSS/JS | Frontend UI without a build system |

---

## Development

### Running tests

```bash
cd backend
venv\Scripts\activate
pytest
```

### Switching AI models

To change the vision models, set:

```env
XAI_VISION_MODEL=<your-xai-vision-model>
OLLAMA_VISION_MODEL=llava:latest
```

To change the text model, update `DEFAULT_MODEL` in `backend/services/llm_service.py` (default: `llama3`).

### Adding a new route

1. Create `backend/routes/your_route.py` with a FastAPI `APIRouter`.
2. Import and register it in `backend/app.py`:
   ```python
   from routes.your_route import router as your_router
   app.include_router(your_router, prefix="/api", tags=["Your Tag"])
   ```

### Environment variables reference

| Variable | Required | Description |
|---|---|---|
| `XAI_API_KEY` | No | xAI key (used if present for image tab) |
| `XAI_VISION_MODEL` | No | Override xAI vision model name |
| `OLLAMA_BASE_URL` | No | Base URL for local Ollama (`http://localhost:11434`) |
| `OLLAMA_VISION_MODEL` | No | Local vision fallback model (`llava:latest`) |
