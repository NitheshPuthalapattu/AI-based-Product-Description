"""
Pydantic models — single source of truth for request/response shapes.
FastAPI uses these for automatic validation, serialisation, and OpenAPI docs.
"""

from pydantic import BaseModel, Field
from typing import Literal, Optional


class ProductRequest(BaseModel):
    """Input payload for the /generateDescription endpoint."""

    name: str = Field(
        ...,
        min_length=2,
        max_length=300,
        description="Product name, e.g. 'Smartphone X200'",
        json_schema_extra={"example": "Smartphone X200"},
    )
    features: str = Field(
        ...,
        min_length=5,
        max_length=1000,
        description="Comma-separated or free-text list of product features.",
        json_schema_extra={"example": "6.5-inch OLED display, 108MP camera, 128 GB storage, 5G"},
    )
    audience: str = Field(
        ...,
        min_length=3,
        max_length=300,
        description="Target audience for the product.",
        json_schema_extra={"example": "photography enthusiasts and tech-savvy users"},
    )
    tone: Literal["formal", "casual"] = Field(
        default="formal",
        description="Writing tone — 'formal' for professional copy, 'casual' for friendly/conversational.",
    )
    max_tokens: int = Field(
        default=350,
        ge=80,
        le=800,
        description="Approximate maximum token budget for the generated description.",
    )


class ProductResponse(BaseModel):
    """Output payload returned by /generateDescription."""

    product_name: str
    tone: str
    description: str
    word_count: int
    model_used: str


class HealthResponse(BaseModel):
    """Returned by the /health endpoint."""

    status: str
    ollama_reachable: bool
    message: Optional[str] = None
