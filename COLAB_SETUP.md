# COLAB_SETUP.md — Running Qwen 2.5 Backend on Google Colab

> Use this guide if you want to use Qwen 2.5 (14B/32B) instead of a local Ollama model.
> Qwen 2.5 is Yugesh's original backend; the default local setup uses Ollama with llama3.

---

## When to use Colab vs local Ollama

| | Local Ollama | Google Colab (Qwen 2.5) |
|--|-------------|------------------------|
| Setup | 5 min | 15 min |
| GPU required | No (slow on CPU) | Yes (free T4) |
| Internet | Not needed | Required |
| Cost | Free | Free (Colab free tier) |
| Speed | Varies | ~6 sec/product on T4 |
| Best for | Testing / small batches | Production / large batches |

---

## Step 1 — Open Google Colab

Go to https://colab.research.google.com and create a new notebook.
Set runtime to **T4 GPU**: Runtime → Change runtime type → T4 GPU.

---

## Step 2 — Install and start the Qwen 2.5 server

Paste and run this in a Colab cell:

```python
# Install Ollama in Colab
!curl -fsSL https://ollama.com/install.sh | sh

# Start Ollama server in background
import subprocess, time
subprocess.Popen(["ollama", "serve"])
time.sleep(5)

# Pull Qwen 2.5 14B (smaller, faster)
!ollama pull qwen2.5:14b

# Or for higher quality:
# !ollama pull qwen2.5:32b
```

---

## Step 3 — Install and start ngrok tunnel

```python
# Install ngrok
!pip install pyngrok -q

from pyngrok import ngrok

# Set your ngrok auth token (get free at https://dashboard.ngrok.com)
ngrok.set_auth_token("YOUR_NGROK_AUTH_TOKEN")

# Expose Ollama port
tunnel = ngrok.connect(11434)
print("Ngrok URL:", tunnel.public_url)
```

Copy the ngrok URL (e.g. `https://abc123.ngrok-free.app`).

---

## Step 4 — Create the /generate endpoint in Colab

```python
from fastapi import FastAPI
from pydantic import BaseModel
import httpx, uvicorn
from threading import Thread

app = FastAPI()

class GenerateRequest(BaseModel):
    prompt: str
    model: str = "qwen2.5:14b"
    max_tokens: int = 350

@app.post("/generate")
async def generate(req: GenerateRequest):
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            "http://localhost:11434/api/generate",
            json={"model": req.model, "prompt": req.prompt, "stream": False,
                  "options": {"num_predict": req.max_tokens, "temperature": 0.75}}
        )
    data = resp.json()
    return {"response": data.get("response", ""), "model": req.model}

def run_server():
    uvicorn.run(app, host="0.0.0.0", port=8080)

Thread(target=run_server, daemon=True).start()
print("Server running on port 8080")
```

---

## Step 5 — Point generate_descriptions.py to Colab

In your local `generate_descriptions.py`, update:

```python
# Replace localhost with your ngrok URL
API_BASE_URL = "https://abc123.ngrok-free.app"
```

Also update `backend/services/llm_service.py` if using the web frontend:

```python
OLLAMA_BASE_URL = "https://abc123.ngrok-free.app"
DEFAULT_MODEL = "qwen2.5:14b"
```

---

## Notes

- The Colab session disconnects after ~12 hours of inactivity — re-run if disconnected.
- Free Colab T4 gives ~15GB VRAM, enough for Qwen 2.5 14B (fits in ~10GB).
- For 32B you need Colab Pro (A100).
- Keep the Colab tab open while running batch generation.
