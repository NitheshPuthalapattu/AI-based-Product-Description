"""
Health route — GET /health
Quick liveness check; also verifies Ollama connectivity.
"""

from fastapi import APIRouter
from models import HealthResponse
from services.llm_service import check_ollama_health

router = APIRouter()


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health_check():
    """
    Returns the API status and whether the local Ollama LLM server is reachable.
    Use this endpoint in CI, monitoring, or the Swagger UI to confirm the system is live.
    """
    reachable, message = await check_ollama_health()
    return HealthResponse(
        status="ok",
        ollama_reachable=reachable,
        message=message,
    )
