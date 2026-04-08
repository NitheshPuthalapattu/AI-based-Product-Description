"""
Description route — POST /api/generateDescription
Core business endpoint: accepts product specs, calls the LLM service,
and returns a structured SEO-friendly description.
"""

from fastapi import APIRouter, HTTPException
from models import ProductRequest, ProductResponse
from services.llm_service import generate_description

router = APIRouter()


@router.post(
    "/generateDescription",
    response_model=ProductResponse,
    summary="Generate an SEO-friendly product description",
)
async def generate_product_description(request: ProductRequest):
    """
    **POST /api/generateDescription**

    Accepts a JSON payload with:
    - `name` — product name
    - `features` — key features (comma-separated or prose)
    - `audience` — target audience description
    - `tone` — `"formal"` (default) or `"casual"`
    - `max_tokens` — approximate length budget (80–800, default 350)

    Returns a structured response containing the generated description,
    word count, and model name used.
    """
    try:
        # Delegate to the LLM service (async, non-blocking)
        description, model_used = await generate_description(
            name=request.name,
            features=request.features,
            audience=request.audience,
            tone=request.tone,
            max_tokens=request.max_tokens,
        )
    except RuntimeError as exc:
        # Convert service-layer errors into proper HTTP responses
        raise HTTPException(status_code=500, detail=str(exc))

    word_count = len(description.split())

    return ProductResponse(
        product_name=request.name,
        tone=request.tone,
        description=description,
        word_count=word_count,
        model_used=model_used,
    )


@router.post(
    "/chatbotCopySettings",
    response_model=ProductResponse,
    summary="Generate copy settings for chatbot",
)
async def chatbot_copy_settings(request: ProductRequest):
    """
    **POST /api/chatbotCopySettings**

    Accepts a JSON payload with:
    - `name` — product name
    - `features` — key features (comma-separated or prose)
    - `audience` — target audience description
    - `tone` — "formal" (default) or "casual"
    - `max_tokens` — approximate length budget (80–800, default 350)

    Returns a structured response containing the generated copy settings.
    """
    try:
        # Delegate to the LLM service (async, non-blocking)
        description, model_used = await generate_description(
            name=request.name,
            features=request.features,
            audience=request.audience,
            tone=request.tone,
            max_tokens=request.max_tokens,
        )
    except RuntimeError as exc:
        # Convert service-layer errors into proper HTTP responses
        raise HTTPException(status_code=500, detail=str(exc))

    word_count = len(description.split())

    return ProductResponse(
        product_name=request.name,
        tone=request.tone,
        description=description,
        word_count=word_count,
        model_used=model_used,
    )
