"""
LLM Service — all Ollama / local-model interaction lives here.
Keeping LLM logic separate from route handlers makes it easy to
swap the model or provider without touching API code.
"""

import asyncio
import httpx
from typing import Tuple

# ─── Configuration ────────────────────────────────────────────────────────────
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"
DEFAULT_MODEL = "llama3"          # Change to any model you have pulled, e.g. "mistral"
REQUEST_TIMEOUT = 120.0           # seconds — LLMs can be slow on CPU


def _build_prompt(name: str, features: str, audience: str, tone: str, max_tokens: int) -> str:
    """
    Craft a detailed, structured prompt that steers the model toward
    SEO-friendly, audience-aware product descriptions.
    """
    tone_guidance = (
        "Use professional, authoritative language. Employ active voice, "
        "precise vocabulary, and a confident brand tone."
        if tone == "formal"
        else
        "Use friendly, conversational language. Speak directly to the reader, "
        "use contractions, and keep it warm and relatable."
    )

    return f"""You are an expert e-commerce copywriter specialising in SEO-optimised product descriptions.

TASK
----
Write a compelling product description for the product below.

PRODUCT DETAILS
---------------
Name        : {name}
Key Features: {features}
Target Audience: {audience}

STYLE GUIDELINES
----------------
Tone : {tone} — {tone_guidance}
Length : approximately {max_tokens // 2} words (2-3 short paragraphs).
Format:
  • Start with a punchy opening sentence that includes the product name.
  • Follow with a paragraph highlighting the top 3 benefits (not just features).
  • Close with a short call-to-action sentence.
  • Naturally weave in SEO-relevant keywords from the product name and features.
  • Do NOT use markdown headers or bullet lists — write in flowing prose.

OUTPUT
------
Return ONLY the product description text. No preamble, no commentary.
"""


async def generate_description(
    name: str,
    features: str,
    audience: str,
    tone: str,
    max_tokens: int,
) -> Tuple[str, str]:
    """
    Call the local Ollama API asynchronously and return (description_text, model_name).
    Raises RuntimeError on any failure so the route layer can convert it to an HTTPException.
    """
    prompt = _build_prompt(name, features, audience, tone, max_tokens)

    payload = {
        "model": DEFAULT_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_predict": max_tokens,
            "temperature": 0.75,
            "top_p": 0.9,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.post(OLLAMA_GENERATE_URL, json=payload)
            response.raise_for_status()
    except httpx.ConnectError:
        raise RuntimeError(
            "Cannot connect to Ollama. Make sure it is running: run `ollama serve` in a terminal."
        )
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(f"Ollama returned HTTP {exc.response.status_code}: {exc.response.text}")
    except httpx.TimeoutException:
        raise RuntimeError("Request to Ollama timed out. The model may need more time or resources.")
    except Exception as exc:
        raise RuntimeError(f"Unexpected error calling Ollama: {exc}")

    data = response.json()
    description = data.get("response", "").strip()
    model_used = data.get("model", DEFAULT_MODEL)

    if not description:
        raise RuntimeError("Ollama returned an empty response. Check the model and prompt.")

    return description, model_used


async def check_ollama_health() -> Tuple[bool, str]:
    """Ping the Ollama server to check availability. Returns (reachable: bool, message: str)."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                models = [m["name"] for m in resp.json().get("models", [])]
                return True, f"Ollama reachable. Available models: {models or ['none pulled yet']}"
            return False, f"Ollama responded with status {resp.status_code}"
    except Exception as exc:
        return False, f"Ollama unreachable: {exc}"
