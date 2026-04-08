"""
Vision Service — Grok Vision API integration for image-based product description generation.
Uses xAI's grok-2-vision-1212 model with vision capabilities to analyze
product images and generate SEO-optimized, high-converting e-commerce copy.
"""

import openai
import base64
import httpx
import os
from typing import Tuple, Optional
from pathlib import Path

# ─── Configuration ────────────────────────────────────────────────────────────
# Grok model with vision capabilities (override via XAI_VISION_MODEL in .env)
GROK_VISION_MODEL = os.environ.get("XAI_VISION_MODEL", "grok-2-vision-latest")
XAI_BASE_URL = "https://api.x.ai/v1"


def _build_vision_prompt(tone: str, primary_keyword: Optional[str] = None) -> str:
    """
    Build the master prompt for image-based product description generation.
    Incorporates the full instruction set for SEO, copywriting, and structure.
    """
    tone_instruction = {
        "friendly": "Warm, approachable, and personable. Speak like a helpful friend who genuinely loves this product.",
        "premium": "Elevated, aspirational, and refined. Evoke luxury and exclusivity without being pretentious.",
        "minimalist": "Clean, precise, and stripped-back. Every word earns its place. No fluff, pure signal.",
        "youthful": "Energetic, bold, and trend-aware. Speak to a digitally-native, confident audience.",
    }.get(tone, "Friendly, warm, and conversational.")

    keyword_instruction = ""
    if primary_keyword:
        keyword_instruction = f"""
SEO REQUIREMENTS:
- Primary keyword: "{primary_keyword}"
- Include the primary keyword ONCE in the product title (max 8 words)
- Include the primary keyword ONCE in the first sentence of the short description
- Weave 2–3 related phrases naturally in the bullet points (related to the product type, use cases, and context)
"""

    return f"""You are an expert e-commerce copywriter. Analyze the product image carefully and generate a high-converting product description for an online store.

STEP 1 — IDENTIFY:
First, identify these product attributes from the image:
- Product type
- Main material(s)
- Color(s)
- Size/approximate dimensions (if visible)
- Style (casual, luxury, sporty, minimal, etc.)
- Likely use cases (who will use it, where, when)

STEP 2 — CREATE THE DESCRIPTION:
Using what you identified, generate ALL of the following:

1. **TITLE** (max 8 words, includes main keyword, must be compelling)

2. **SHORT DESCRIPTION** (2–3 sentences, max 80–100 words)
   - Focus on BENEFITS to the customer, not just features
   - First sentence must include the primary keyword naturally

3. **BULLET POINTS** (4–6 bullets, each in format: Feature – benefit for the customer)
   Example: "Noise-cancelling technology – lets you focus deeply without distractions, even in crowded spaces"

4. **SOCIAL PROOF LINE** (1 sentence, e.g., "Trusted by fitness enthusiasts for its resilient, sweat-proof build.")

5. **CALL TO ACTION** (1 punchy sentence, e.g., "Add it to your cart and upgrade your daily routine.")

TONE: {tone.capitalize()} — {tone_instruction}

LANGUAGE RULES:
- Write in simple, clear English that a 12-year-old can understand
- Avoid generic phrases like "high quality" or "best product" — be specific about what you SEE
- If any detail (material, size) is not visible, say "not specified" or describe generically ("soft fabric")
- Do NOT invent details that aren't visible in the image
{keyword_instruction}

OUTPUT FORMAT — Return EXACTLY this structure (use these exact labels):
TITLE: [your title here]
SHORT DESCRIPTION: [your 2-3 sentence description]
BULLETS:
• [Feature] – [benefit]
• [Feature] – [benefit]
• [Feature] – [benefit]
• [Feature] – [benefit]
SOCIAL PROOF: [your social proof line]
CTA: [your call to action]"""


def _parse_vision_response(raw_text: str) -> dict:
    """
    Parse the structured response from Claude Vision into a clean dict.
    """
    result = {
        "title": "",
        "short_description": "",
        "bullets": [],
        "social_proof": "",
        "cta": "",
        "raw": raw_text,
    }

    lines = raw_text.strip().split("\n")
    current_section = None
    bullet_lines = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        if line.upper().startswith("TITLE:"):
            result["title"] = line[6:].strip().lstrip("*").rstrip("*").strip()
            current_section = "title"
        elif line.upper().startswith("SHORT DESCRIPTION:"):
            result["short_description"] = line[18:].strip()
            current_section = "short_description"
        elif line.upper().startswith("BULLETS:"):
            current_section = "bullets"
        elif line.upper().startswith("SOCIAL PROOF:"):
            result["social_proof"] = line[13:].strip()
            current_section = "social_proof"
        elif line.upper().startswith("CTA:"):
            result["cta"] = line[4:].strip()
            current_section = "cta"
        elif current_section == "bullets" and (line.startswith("•") or line.startswith("-") or line.startswith("*")):
            clean = line.lstrip("•-* ").strip()
            if clean:
                bullet_lines.append(clean)
        elif current_section == "short_description" and result["short_description"]:
            # Multi-line short description
            result["short_description"] += " " + line
        elif current_section == "title" and result["title"]:
            pass  # title is single line

    result["bullets"] = bullet_lines

    # Fallback: if parsing failed, return raw text in title
    if not result["title"] and raw_text:
        result["title"] = "Product Description Generated"
        result["short_description"] = raw_text[:500]

    return result


async def analyze_image_from_base64(
    image_data: str,
    media_type: str,
    tone: str = "friendly",
    primary_keyword: Optional[str] = None,
) -> Tuple[dict, str]:
    """
    Analyze a base64-encoded product image using Grok Vision.
    Returns (parsed_description_dict, model_used).
    """
    client = openai.OpenAI(
        api_key=os.environ.get("XAI_API_KEY"),
        base_url=XAI_BASE_URL,
    )

    prompt = _build_vision_prompt(tone, primary_keyword)

    # Build the data URL for the base64 image (OpenAI-compatible format)
    data_url = f"data:{media_type};base64,{image_data}"

    try:
        response = client.chat.completions.create(
            model=GROK_VISION_MODEL,
            max_tokens=1500,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": data_url},
                        },
                        {
                            "type": "text",
                            "text": prompt,
                        },
                    ],
                }
            ],
        )

        raw_response = response.choices[0].message.content
        parsed = _parse_vision_response(raw_response)
        return parsed, GROK_VISION_MODEL

    except openai.AuthenticationError:
        raise RuntimeError(
            "Invalid xAI API key. Please set XAI_API_KEY environment variable."
        )
    except openai.RateLimitError:
        raise RuntimeError("xAI API rate limit reached. Please try again in a moment.")
    except openai.PermissionDeniedError:
        raise RuntimeError(
            "xAI access denied. Check team credits/license in xAI console and ensure XAI_API_KEY has vision access."
        )
    except openai.APIError as e:
        message = str(e)
        if "doesn't have any credits" in message or "does not have permission" in message:
            raise RuntimeError(
                "xAI account has no credits/license. Add credits in xAI console, then retry."
            )
        raise RuntimeError(f"Grok API error: {message}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error calling Grok Vision: {str(e)}")


async def analyze_image_from_url(
    image_url: str,
    tone: str = "friendly",
    primary_keyword: Optional[str] = None,
) -> Tuple[dict, str]:
    """
    Pass an image URL directly to Grok Vision (no need to download first).
    Grok supports direct image URLs in the OpenAI-compatible format.
    """
    client = openai.OpenAI(
        api_key=os.environ.get("XAI_API_KEY"),
        base_url=XAI_BASE_URL,
    )

    prompt = _build_vision_prompt(tone, primary_keyword)

    try:
        response = client.chat.completions.create(
            model=GROK_VISION_MODEL,
            max_tokens=1500,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": image_url},
                        },
                        {
                            "type": "text",
                            "text": prompt,
                        },
                    ],
                }
            ],
        )

        raw_response = response.choices[0].message.content
        parsed = _parse_vision_response(raw_response)
        return parsed, GROK_VISION_MODEL

    except openai.AuthenticationError:
        raise RuntimeError(
            "Invalid xAI API key. Please set XAI_API_KEY environment variable."
        )
    except openai.RateLimitError:
        raise RuntimeError("xAI API rate limit reached. Please try again in a moment.")
    except openai.PermissionDeniedError:
        raise RuntimeError(
            "xAI access denied. Check team credits/license in xAI console and ensure XAI_API_KEY has vision access."
        )
    except openai.APIError as e:
        message = str(e)
        if "doesn't have any credits" in message or "does not have permission" in message:
            raise RuntimeError(
                "xAI account has no credits/license. Add credits in xAI console, then retry."
            )
        raise RuntimeError(f"Grok API error: {message}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error calling Grok Vision: {str(e)}")
