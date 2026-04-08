"""
Vision Route — POST /api/describeImage
Accepts a product image (file upload or URL) and returns a full structured
SEO-optimized product description powered by Claude Vision API.
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import base64
import httpx

from services.vision_service import analyze_image_from_base64, analyze_image_from_url

router = APIRouter()

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
MAX_IMAGE_SIZE_MB = 5


def _vision_fallback_payload(tone: str, primary_keyword: Optional[str], reason: str) -> dict:
    keyword = (primary_keyword or "your product").strip() or "your product"
    return {
        "title": f"{keyword.title()} - Product Copy Pending Vision Access",
        "short_description": (
            "Vision generation is temporarily unavailable. "
            "Please add xAI credits/license and retry, or use the Manual Entry tab to generate copy now."
        ),
        "bullets": [
            "Vision service unavailable - no image analysis was performed",
            "Manual generation is available in this app",
            "Try again after enabling xAI model access",
        ],
        "social_proof": "Teams use this fallback to keep product publishing moving without blocking workflows.",
        "cta": "Use Manual Entry now, then re-run Image to Copy once vision access is active.",
        "tone": tone,
        "primary_keyword": primary_keyword or None,
        "model_used": "fallback-manual",
        "vision_available": False,
        "fallback_reason": reason,
    }


class ImageURLRequest(BaseModel):
    url: str
    tone: Optional[str] = "friendly"
    primary_keyword: Optional[str] = None


@router.post(
    "/describeImage",
    summary="Generate SEO product description from image upload",
)
async def describe_image_upload(
    image: UploadFile = File(...),
    tone: str = Form(default="friendly"),
    primary_keyword: str = Form(default=""),
):
    """
    **POST /api/describeImage**

    Upload a product image and receive a complete SEO-optimized description.

    Form fields:
    - `image` — Product image file (JPEG, PNG, GIF, or WebP, max 5MB)
    - `tone` — One of: `friendly`, `premium`, `minimalist`, `youthful`
    - `primary_keyword` — Optional SEO keyword to embed in title and description
    """
    # Validate content type
    content_type = image.content_type or "image/jpeg"
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image type: {content_type}. Use JPEG, PNG, GIF, or WebP.",
        )

    # Read and size-check
    image_bytes = await image.read()
    size_mb = len(image_bytes) / (1024 * 1024)
    if size_mb > MAX_IMAGE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"Image too large ({size_mb:.1f}MB). Maximum allowed size is {MAX_IMAGE_SIZE_MB}MB.",
        )

    image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")

    try:
        parsed, model_used = await analyze_image_from_base64(
            image_data=image_b64,
            media_type=content_type,
            tone=tone,
            primary_keyword=primary_keyword or None,
        )
    except RuntimeError as exc:
        return _vision_fallback_payload(tone=tone, primary_keyword=primary_keyword or None, reason=str(exc))

    return {
        "title": parsed["title"],
        "short_description": parsed["short_description"],
        "bullets": parsed["bullets"],
        "social_proof": parsed["social_proof"],
        "cta": parsed["cta"],
        "tone": tone,
        "primary_keyword": primary_keyword or None,
        "model_used": model_used,
        "vision_available": True,
    }


@router.post(
    "/describeImageFromURL",
    summary="Generate SEO product description from image URL",
)
async def describe_image_from_url(request: ImageURLRequest):
    """
    **POST /api/describeImageFromURL**

    Provide a product image URL and receive a complete SEO-optimized description.

    Body fields:
    - `url` — Public URL of a product image
    - `tone` — One of: `friendly`, `premium`, `minimalist`, `youthful`
    - `primary_keyword` — Optional SEO keyword to embed in title and description
    """
    if not request.url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="URL must start with http:// or https://")

    try:
        parsed, model_used = await analyze_image_from_url(
            image_url=request.url,
            tone=request.tone or "friendly",
            primary_keyword=request.primary_keyword,
        )
    except RuntimeError as exc:
        return _vision_fallback_payload(
            tone=request.tone or "friendly",
            primary_keyword=request.primary_keyword,
            reason=str(exc),
        )

    return {
        "title": parsed["title"],
        "short_description": parsed["short_description"],
        "bullets": parsed["bullets"],
        "social_proof": parsed["social_proof"],
        "cta": parsed["cta"],
        "tone": request.tone,
        "primary_keyword": request.primary_keyword,
        "model_used": model_used,
        "vision_available": True,
    }
