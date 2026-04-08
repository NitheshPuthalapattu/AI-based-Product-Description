"""
generate_descriptions.py — Batch Product Description Generator
==============================================================
Reads product data from an Excel file, calls the local FastAPI backend
(which in turn calls Ollama), and saves generated descriptions back to Excel.

Usage:
    python generate_descriptions.py

Requirements:
    pip install pandas openpyxl httpx tqdm asyncio

Configuration:
    Edit the CONFIG block below before running.
"""

import asyncio
import json
import os
import re
import time
from pathlib import Path

import httpx
import pandas as pd
from tqdm import tqdm

# ─── CONFIG — edit these before running ───────────────────────────────────────

# Path to your Excel input file (must have columns: name, features, audience)
INPUT_FILE = "Input_File.xlsx"

# Path to save the output Excel file
OUTPUT_FILE = "Output_Descriptions.xlsx"

# Your FastAPI backend URL (run `python run.py` first, or set ngrok URL)
API_BASE_URL = "http://localhost:8000"

# Target language for generation.
# Supported: "Dutch", "German", "French", "Italian", "Spanish", "Polish", None (English)
TRANSLATION_LANGUAGE = None  # Set to e.g. "Dutch" for multilingual generation

# Writing tone: "formal" or "casual"
TONE = "formal"

# Max tokens per description (80–800)
MAX_TOKENS = 350

# Number of concurrent API calls (higher = faster, but may overload local LLM)
SEMAPHORE_LIMIT = 3

# How often to auto-save progress (every N products)
BATCH_SIZE = 10

# Quality control thresholds
ENGLISH_LEAK_THRESHOLD = 30.0   # % — retry if non-English description has too many English words
MAX_RETRIES = 2                  # Number of retries on quality failure

# Optional character limits (set to None to disable)
MAX_CHAR_LIMIT = None   # e.g. 500
MIN_CHAR_LIMIT = None   # e.g. 100

# Blocked words — descriptions containing these will be flagged for review
BLOCKED_WORDS = ["discount", "sale", "limited offer", "click here"]

# ─── END CONFIG ───────────────────────────────────────────────────────────────


# Common English words for leak detection
EN_HINT_WORDS = {
    "the", "and", "for", "with", "this", "that", "are", "has", "have",
    "our", "your", "you", "its", "not", "but", "from", "use", "all",
    "can", "will", "also", "more", "most", "very", "just", "new",
    "high", "best", "top", "one", "two", "three", "get", "made",
    "been", "make", "into", "each", "many", "only", "when", "them",
    "than", "then", "some", "what", "out", "their", "they", "perfect",
    "great", "good", "ideal", "easy", "fast", "smart", "design",
    "quality", "style", "life", "time", "day", "way", "set", "fit",
    "size", "color", "black", "white", "free", "full", "long", "short",
    "light", "heavy", "soft", "hard", "warm", "cool", "clean", "safe",
}

FOREIGN_SCRIPT_RE = re.compile(
    r"[\u4e00-\u9fff"       # Chinese
    r"\u0400-\u04ff"        # Cyrillic
    r"\u0600-\u06ff"        # Arabic
    r"\u3040-\u30ff]"       # Japanese
)

META_TEXT_RE = re.compile(
    r"^(here is|here's|updated|revised|below is|the following|"
    r"product description[:\-]|description[:\-]|note[:\-])",
    re.IGNORECASE,
)


# ─── Quality helpers ──────────────────────────────────────────────────────────

def english_leak_pct(text: str) -> float:
    """Return the percentage of words that look like English in the text."""
    words = re.findall(r"\b[a-zA-Z]+\b", text.lower())
    if not words:
        return 0.0
    en_count = sum(1 for w in words if w in EN_HINT_WORDS)
    return (en_count / len(words)) * 100


def has_foreign_script(text: str) -> bool:
    return bool(FOREIGN_SCRIPT_RE.search(text))


def clean_meta_text(text: str) -> str:
    """Strip AI preamble lines and bullet markers from a description."""
    lines = text.strip().splitlines()
    cleaned = []
    for line in lines:
        line = line.strip()
        # Remove bullet markers
        line = re.sub(r"^[\•\-\*\>]\s*", "", line)
        # Remove meta opening lines
        if META_TEXT_RE.match(line):
            continue
        if line:
            cleaned.append(line)
    return " ".join(cleaned).strip()


def check_blocked_words(text: str) -> list:
    found = [w for w in BLOCKED_WORDS if w.lower() in text.lower()]
    return found


def check_char_limits(text: str):
    issues = []
    if MAX_CHAR_LIMIT and len(text) > MAX_CHAR_LIMIT:
        issues.append(f"too_long ({len(text)} > {MAX_CHAR_LIMIT})")
    if MIN_CHAR_LIMIT and len(text) < MIN_CHAR_LIMIT:
        issues.append(f"too_short ({len(text)} < {MIN_CHAR_LIMIT})")
    return issues


# ─── API call ─────────────────────────────────────────────────────────────────

async def call_api(
    client: httpx.AsyncClient,
    name: str,
    features: str,
    audience: str,
    tone: str = TONE,
    max_tokens: int = MAX_TOKENS,
    language_hint: str = None,
) -> dict:
    """
    POST to /api/generateDescription and return the JSON response dict.
    If TRANSLATION_LANGUAGE is set, we inject a language instruction into
    the audience field so the LLM generates directly in the target language.
    """
    # Inject language instruction for multilingual generation
    if language_hint:
        audience_with_lang = (
            f"{audience}. IMPORTANT: Write the entire description in {language_hint} only. "
            f"Do not use any English words. Generate native {language_hint} copy."
        )
    else:
        audience_with_lang = audience

    payload = {
        "name": str(name),
        "features": str(features),
        "audience": audience_with_lang,
        "tone": tone,
        "max_tokens": max_tokens,
    }

    try:
        response = await client.post(
            f"{API_BASE_URL}/api/generateDescription",
            json=payload,
            timeout=120.0,
        )
        response.raise_for_status()
        return response.json()
    except httpx.ConnectError:
        raise RuntimeError(
            f"Cannot reach API at {API_BASE_URL}. "
            "Is the backend running? Try: python run.py"
        )
    except httpx.HTTPStatusError as e:
        raise RuntimeError(f"API returned {e.response.status_code}: {e.response.text}")


# ─── Per-product processing ───────────────────────────────────────────────────

async def process_product(
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    row: dict,
    index: int,
) -> dict:
    """Generate, validate, and clean a description for a single product row."""
    name = row.get("name", row.get("Name", row.get("product_name", f"Product {index}")))
    features = row.get("features", row.get("Features", row.get("key_features", "")))
    audience = row.get("audience", row.get("Audience", row.get("target_audience", "general consumers")))

    result = {
        "original_index": index,
        "name": name,
        "features": features,
        "audience": audience,
        "description": "",
        "word_count": 0,
        "model_used": "",
        "english_leak_pct": 0.0,
        "quality_flags": [],
        "retries": 0,
        "status": "pending",
    }

    async with semaphore:
        for attempt in range(MAX_RETRIES + 1):
            try:
                data = await call_api(
                    client, name, features, audience,
                    language_hint=TRANSLATION_LANGUAGE,
                )
                raw_desc = data.get("description", "")
                desc = clean_meta_text(raw_desc)

                flags = []

                # Foreign script check
                if has_foreign_script(desc):
                    flags.append("foreign_script")
                    if attempt < MAX_RETRIES:
                        result["retries"] += 1
                        continue

                # English leak check (only for non-English targets)
                if TRANSLATION_LANGUAGE:
                    leak = english_leak_pct(desc)
                    result["english_leak_pct"] = round(leak, 1)
                    if leak > ENGLISH_LEAK_THRESHOLD:
                        flags.append(f"english_leak_{leak:.0f}pct")
                        if attempt < MAX_RETRIES:
                            result["retries"] += 1
                            continue

                # Blocked words check
                blocked = check_blocked_words(desc)
                if blocked:
                    flags.append(f"blocked_words:{','.join(blocked)}")

                # Character limit checks
                char_issues = check_char_limits(desc)
                flags.extend(char_issues)

                result["description"] = desc
                result["word_count"] = data.get("word_count", len(desc.split()))
                result["model_used"] = data.get("model_used", "unknown")
                result["quality_flags"] = flags
                result["status"] = "review_needed" if flags else "ok"
                break

            except RuntimeError as e:
                result["quality_flags"] = [f"error: {e}"]
                result["status"] = "error"
                break

        else:
            # Exhausted retries — keep last attempt's output
            if not result["description"]:
                result["status"] = "failed"

    return result


# ─── Batch runner ─────────────────────────────────────────────────────────────

async def run_batch(df: pd.DataFrame) -> list:
    """Process all rows concurrently with semaphore-controlled concurrency."""
    semaphore = asyncio.Semaphore(SEMAPHORE_LIMIT)
    results = []

    async with httpx.AsyncClient() as client:
        # Check health first
        try:
            health = await client.get(f"{API_BASE_URL}/health", timeout=10)
            health_data = health.json()
            if not health_data.get("ollama_reachable"):
                print(f"⚠  Warning: Ollama may not be reachable — {health_data.get('message')}")
            else:
                print(f"✅ Backend healthy. {health_data.get('message')}")
        except Exception as e:
            print(f"❌ Cannot reach backend at {API_BASE_URL}: {e}")
            print("   Start the backend first: cd backend && python run.py")
            return []

        rows = df.to_dict(orient="records")
        tasks = [
            process_product(client, semaphore, row, idx)
            for idx, row in enumerate(rows)
        ]

        print(f"\n🚀 Processing {len(tasks)} products "
              f"({'→ ' + TRANSLATION_LANGUAGE if TRANSLATION_LANGUAGE else 'English'}, "
              f"{TONE} tone, {SEMAPHORE_LIMIT} concurrent)…\n")

        completed = 0
        checkpoint_results = []

        with tqdm(total=len(tasks), unit="product", colour="green") as pbar:
            for coro in asyncio.as_completed(tasks):
                result = await coro
                results.append(result)
                checkpoint_results.append(result)
                completed += 1
                pbar.update(1)

                # Auto-save checkpoint every BATCH_SIZE products
                if completed % BATCH_SIZE == 0:
                    _save_checkpoint(checkpoint_results, completed)
                    checkpoint_results = []

    return results


def _save_checkpoint(results: list, completed: int):
    """Save intermediate results to a checkpoint file."""
    checkpoint_path = OUTPUT_FILE.replace(".xlsx", f"_checkpoint_{completed}.xlsx")
    df_cp = pd.DataFrame(results)
    df_cp.to_excel(checkpoint_path, index=False)
    tqdm.write(f"   💾 Checkpoint saved: {checkpoint_path}")


# ─── Save output ──────────────────────────────────────────────────────────────

def save_output(original_df: pd.DataFrame, results: list):
    """Merge results back into the original dataframe and save."""
    results_df = pd.DataFrame(results).sort_values("original_index")

    # Add generated columns to original
    output_df = original_df.copy()
    output_df["generated_description"] = results_df["description"].values
    output_df["word_count"] = results_df["word_count"].values
    output_df["model_used"] = results_df["model_used"].values
    output_df["quality_flags"] = results_df["quality_flags"].apply(
        lambda f: "; ".join(f) if f else "clean"
    ).values
    output_df["status"] = results_df["status"].values
    output_df["retries"] = results_df["retries"].values

    if TRANSLATION_LANGUAGE:
        output_df["english_leak_pct"] = results_df["english_leak_pct"].values

    output_df.to_excel(OUTPUT_FILE, index=False)
    print(f"\n✅ Saved {len(output_df)} rows → {OUTPUT_FILE}")

    # Split into ready vs review-needed
    ready = output_df[output_df["status"] == "ok"]
    review = output_df[output_df["status"] != "ok"]

    if len(ready) > 0:
        ready_path = OUTPUT_FILE.replace(".xlsx", "_ready_to_publish.xlsx")
        ready.to_excel(ready_path, index=False)
        print(f"   📗 Ready to publish: {len(ready)} products → {ready_path}")

    if len(review) > 0:
        review_path = OUTPUT_FILE.replace(".xlsx", "_needs_review.xlsx")
        review.to_excel(review_path, index=False)
        print(f"   📙 Needs review: {len(review)} products → {review_path}")


# ─── Stats summary ────────────────────────────────────────────────────────────

def print_summary(results: list, elapsed: float):
    total = len(results)
    ok = sum(1 for r in results if r["status"] == "ok")
    errors = sum(1 for r in results if r["status"] == "error")
    retried = sum(1 for r in results if r["retries"] > 0)

    print("\n" + "═" * 50)
    print("  📊 GENERATION SUMMARY")
    print("═" * 50)
    print(f"  Total products   : {total}")
    print(f"  ✅ Clean (ok)    : {ok}  ({ok/total*100:.0f}%)")
    print(f"  ⚠  Needs review  : {total - ok - errors}")
    print(f"  ❌ Errors        : {errors}")
    print(f"  🔄 Retried       : {retried}")
    print(f"  ⏱  Time elapsed  : {elapsed:.0f}s ({elapsed/total:.1f}s/product)")
    if TRANSLATION_LANGUAGE:
        leaks = [r["english_leak_pct"] for r in results if r["english_leak_pct"] > 0]
        if leaks:
            avg_leak = sum(leaks) / len(leaks)
            print(f"  🌐 Avg EN leak   : {avg_leak:.1f}%")
    print("═" * 50 + "\n")


# ─── Entry point ──────────────────────────────────────────────────────────────

def main():
    print("\n" + "═" * 50)
    print("  🤖 AUTO PRODUCT DESCRIPTION GENERATOR")
    print("═" * 50)
    print(f"  Input  : {INPUT_FILE}")
    print(f"  Output : {OUTPUT_FILE}")
    print(f"  Lang   : {TRANSLATION_LANGUAGE or 'English'}")
    print(f"  Tone   : {TONE}")
    print(f"  API    : {API_BASE_URL}")
    print("═" * 50 + "\n")

    # Load input file
    if not Path(INPUT_FILE).exists():
        print(f"❌ Input file not found: {INPUT_FILE}")
        print("   Create an Excel file with columns: name, features, audience")
        print("   Then update INPUT_FILE in the CONFIG block at the top of this script.")
        return

    df = pd.read_excel(INPUT_FILE)
    print(f"📂 Loaded {len(df)} rows from {INPUT_FILE}")
    print(f"   Columns found: {list(df.columns)}\n")

    # Validate required columns (flexible naming)
    name_cols = [c for c in df.columns if c.lower() in ("name", "product_name", "product")]
    feat_cols = [c for c in df.columns if c.lower() in ("features", "key_features", "specs")]
    if not name_cols or not feat_cols:
        print("⚠  Could not find 'name'/'features' columns.")
        print("   Your Excel should have at least: name, features")
        print("   Optional: audience (defaults to 'general consumers')")

    t0 = time.time()
    results = asyncio.run(run_batch(df))

    if results:
        elapsed = time.time() - t0
        save_output(df, results)
        print_summary(results, elapsed)
    else:
        print("❌ No results generated. Check backend connectivity.")


if __name__ == "__main__":
    main()
