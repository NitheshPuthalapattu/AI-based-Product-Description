"""
Test Suite — Auto Product Description Generator
Uses FastAPI's TestClient (wraps httpx) for synchronous test execution.
Run with:  pytest tests/ -v
"""

import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient

# Import the FastAPI app instance
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import app

client = TestClient(app)

# ─── Health Endpoint ──────────────────────────────────────────────────────────

def test_health_returns_200():
    """GET /health must always return HTTP 200."""
    with patch(
        "routes.health.check_ollama_health",
        new=AsyncMock(return_value=(True, "Ollama reachable. Available models: ['llama3']")),
    ):
        response = client.get("/health")
    assert response.status_code == 200


def test_health_schema():
    """Health response must contain 'status' and 'ollama_reachable' fields."""
    with patch(
        "routes.health.check_ollama_health",
        new=AsyncMock(return_value=(True, "OK")),
    ):
        data = client.get("/health").json()
    assert "status" in data
    assert "ollama_reachable" in data
    assert data["status"] == "ok"


def test_health_when_ollama_down():
    """Health endpoint must NOT crash when Ollama is unreachable."""
    with patch(
        "routes.health.check_ollama_health",
        new=AsyncMock(return_value=(False, "Ollama unreachable: Connection refused")),
    ):
        response = client.get("/health")
    assert response.status_code == 200          # API itself is still up
    assert response.json()["ollama_reachable"] is False


# ─── generateDescription Endpoint ────────────────────────────────────────────

VALID_PAYLOAD = {
    "name": "Smartphone X200",
    "features": "6.5-inch OLED, 108MP camera, 5G, 128GB storage",
    "audience": "photography enthusiasts and tech-savvy users",
    "tone": "formal",
    "max_tokens": 200,
}

MOCK_DESCRIPTION = (
    "The Smartphone X200 redefines mobile photography. "
    "Its 108MP camera captures breathtaking detail in every shot, "
    "while the vivid 6.5-inch OLED display brings images to life. "
    "Stay ahead of the curve with lightning-fast 5G connectivity "
    "and spacious 128GB storage — the ultimate companion for the modern creator."
)


def test_generate_returns_200():
    """Valid payload should return HTTP 200."""
    with patch(
        "routes.description.generate_description",
        new=AsyncMock(return_value=(MOCK_DESCRIPTION, "llama3")),
    ):
        response = client.post("/api/generateDescription", json=VALID_PAYLOAD)
    assert response.status_code == 200


def test_generate_response_schema():
    """Response must contain all required fields with correct types."""
    with patch(
        "routes.description.generate_description",
        new=AsyncMock(return_value=(MOCK_DESCRIPTION, "llama3")),
    ):
        data = client.post("/api/generateDescription", json=VALID_PAYLOAD).json()

    assert data["product_name"] == VALID_PAYLOAD["name"]
    assert data["tone"] == VALID_PAYLOAD["tone"]
    assert isinstance(data["description"], str)
    assert len(data["description"]) > 0
    assert isinstance(data["word_count"], int)
    assert data["word_count"] > 0
    assert data["model_used"] == "llama3"


def test_generate_casual_tone():
    """Casual tone option must be accepted and echoed back."""
    payload = {**VALID_PAYLOAD, "tone": "casual"}
    with patch(
        "routes.description.generate_description",
        new=AsyncMock(return_value=(MOCK_DESCRIPTION, "llama3")),
    ):
        data = client.post("/api/generateDescription", json=payload).json()
    assert data["tone"] == "casual"


def test_generate_missing_name_returns_422():
    """Missing required field 'name' must trigger Pydantic validation error (422)."""
    bad_payload = {k: v for k, v in VALID_PAYLOAD.items() if k != "name"}
    response = client.post("/api/generateDescription", json=bad_payload)
    assert response.status_code == 422


def test_generate_name_too_short_returns_422():
    """Product name shorter than min_length=2 must be rejected."""
    payload = {**VALID_PAYLOAD, "name": "X"}
    response = client.post("/api/generateDescription", json=payload)
    assert response.status_code == 422


def test_generate_invalid_tone_returns_422():
    """Tone values other than 'formal'/'casual' must be rejected."""
    payload = {**VALID_PAYLOAD, "tone": "aggressive"}
    response = client.post("/api/generateDescription", json=payload)
    assert response.status_code == 422


def test_generate_max_tokens_out_of_range_returns_422():
    """max_tokens below 80 or above 800 must be rejected."""
    payload_low = {**VALID_PAYLOAD, "max_tokens": 5}
    payload_high = {**VALID_PAYLOAD, "max_tokens": 9999}
    assert client.post("/api/generateDescription", json=payload_low).status_code == 422
    assert client.post("/api/generateDescription", json=payload_high).status_code == 422


def test_generate_ollama_failure_returns_500():
    """If the LLM service raises RuntimeError, the API must return HTTP 500."""
    with patch(
        "routes.description.generate_description",
        new=AsyncMock(side_effect=RuntimeError("Cannot connect to Ollama")),
    ):
        response = client.post("/api/generateDescription", json=VALID_PAYLOAD)
    assert response.status_code == 500
    assert "Cannot connect to Ollama" in response.json()["detail"]


def test_word_count_accuracy():
    """word_count in the response must match the actual word count of the description."""
    with patch(
        "routes.description.generate_description",
        new=AsyncMock(return_value=(MOCK_DESCRIPTION, "llama3")),
    ):
        data = client.post("/api/generateDescription", json=VALID_PAYLOAD).json()
    assert data["word_count"] == len(MOCK_DESCRIPTION.split())


# ─── generate Endpoint ───────────────────────────────────────────────────────

def test_generate_description():
    payload = {
        "name": "Test Product",
        "features": "Feature1, Feature2",
        "audience": "Test Audience",
        "tone": "formal",
        "max_tokens": 300
    }

    with patch(
        "routes.description.generate_description",
        new=AsyncMock(return_value=("Test Product with Feature1 and Feature2 for Test Audience.", "llama3")),
    ):
        response = client.post("/api/generateDescription", json=payload)
    assert response.status_code == 200
    assert "description" in response.json()
    assert "Test Product" in response.json()["description"]
    assert "Feature1" in response.json()["description"]
    assert "Feature2" in response.json()["description"]
