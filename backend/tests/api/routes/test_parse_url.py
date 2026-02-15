"""Tests for POST /api/v1/recipes/parse/url endpoint."""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.core.config import settings
from app.services.url_extraction import URLExtractionService

NORMALIZED_EXTRACTION = {
    "title": "Mock Extracted Recipe",
    "description": "Extracted from URL",
    "servings": 4,
    "preparation_time_minutes": 10,
    "cooking_time_minutes": 20,
    "difficulty_level": "easy",
    "cuisine_tags": ["italian"],
    "dietary_tags": [],
    "source_type": "url",
    "source_url": "https://example.com/recipe",
    "ingredients": [
        {
            "ingredient_name": "pasta",
            "quantity": 200,
            "unit": "g",
            "notes": None,
            "sequence_order": 1,
        },
    ],
    "instructions": [
        {"step_number": 1, "instruction_text": "Cook pasta", "duration_minutes": 10},
    ],
}


def _mock_extract(
    return_value: dict | None = None, side_effect: Exception | None = None
):
    """Return a patch for URLExtractionService.extract_from_url."""
    mock = AsyncMock(
        return_value=return_value or NORMALIZED_EXTRACTION, side_effect=side_effect
    )
    return patch.object(URLExtractionService, "extract_from_url", mock)


def test_parse_url_success(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    with _mock_extract():
        r = client.post(
            f"{settings.API_V1_STR}/recipes/parse/url",
            headers=superuser_token_headers,
            json={"url": "https://example.com/recipe"},
        )
    assert r.status_code == 200
    body = r.json()
    assert body["extracted"]["title"] == "Mock Extracted Recipe"
    assert body["source_url"] == "https://example.com/recipe"
    assert body["recipe"] is None


def test_parse_url_auto_save(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    with _mock_extract():
        r = client.post(
            f"{settings.API_V1_STR}/recipes/parse/url",
            headers=superuser_token_headers,
            json={"url": "https://example.com/recipe", "auto_save": True},
        )
    assert r.status_code == 200
    body = r.json()
    assert body["recipe"] is not None
    assert body["recipe"]["title"] == "Mock Extracted Recipe"
    assert "id" in body["recipe"]


def test_parse_url_validation_error(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    from app.services.url_extraction import URLValidationError

    with _mock_extract(side_effect=URLValidationError("Invalid URL scheme 'ftp'")):
        r = client.post(
            f"{settings.API_V1_STR}/recipes/parse/url",
            headers=superuser_token_headers,
            json={"url": "https://example.com/recipe"},
        )
    assert r.status_code == 400
    assert "Invalid URL scheme" in r.json()["detail"]


def test_parse_url_fetch_error(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    from app.services.url_extraction import URLFetchError

    with _mock_extract(side_effect=URLFetchError("HTTP 404: Not Found")):
        r = client.post(
            f"{settings.API_V1_STR}/recipes/parse/url",
            headers=superuser_token_headers,
            json={"url": "https://example.com/missing"},
        )
    assert r.status_code == 502
    assert "404" in r.json()["detail"]


def test_parse_url_extraction_validation_error(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    from app.services.recipe_extraction import ExtractionValidationError

    with _mock_extract(side_effect=ExtractionValidationError("too short")):
        r = client.post(
            f"{settings.API_V1_STR}/recipes/parse/url",
            headers=superuser_token_headers,
            json={"url": "https://example.com/empty-page"},
        )
    assert r.status_code == 422
    assert "too short" in r.json()["detail"]


def test_parse_url_too_short_url(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.post(
        f"{settings.API_V1_STR}/recipes/parse/url",
        headers=superuser_token_headers,
        json={"url": "x"},
    )
    assert r.status_code == 422  # Pydantic validation: min_length=10


def test_parse_url_requires_auth(client: TestClient) -> None:
    r = client.post(
        f"{settings.API_V1_STR}/recipes/parse/url",
        json={"url": "https://example.com/recipe"},
    )
    assert r.status_code == 401
