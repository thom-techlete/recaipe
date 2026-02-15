"""Tests for POST /api/v1/recipes/parse/text endpoint."""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.core.config import settings

VALID_EXTRACTION = {
    "title": "Classic Tomato Soup",
    "description": "A simple tomato soup",
    "servings": 4,
    "preparation_time_minutes": 10,
    "cooking_time_minutes": 30,
    "difficulty_level": "easy",
    "cuisine_tags": ["american"],
    "dietary_tags": ["vegetarian"],
    "ingredients": [
        {
            "ingredient_name": "tomatoes",
            "quantity": 6,
            "unit": "pieces",
            "notes": "ripe",
        },
    ],
    "instructions": [
        {"step_number": 1, "instruction_text": "Cook tomatoes", "duration_minutes": 25},
    ],
}


def _mock_service_extract(
    return_value: dict | None = None, side_effect: Exception | None = None
):
    """Return a patch context manager that mocks RecipeExtractionService.extract_from_text."""
    mock = AsyncMock(
        return_value=return_value or VALID_EXTRACTION, side_effect=side_effect
    )
    return patch(
        "app.api.routes.recipes.RecipeExtractionService.extract_from_text",
        mock,
    )


def test_parse_text_success(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    with _mock_service_extract():
        r = client.post(
            f"{settings.API_V1_STR}/recipes/parse/text",
            headers=superuser_token_headers,
            json={
                "text": "Here is a recipe for tomato soup with tomatoes and olive oil"
            },
        )
    assert r.status_code == 200
    body = r.json()
    assert body["extracted"]["title"] == "Classic Tomato Soup"
    assert body["recipe"] is None  # auto_save=False by default


def test_parse_text_auto_save(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    with _mock_service_extract():
        r = client.post(
            f"{settings.API_V1_STR}/recipes/parse/text",
            headers=superuser_token_headers,
            json={
                "text": "Here is a recipe for tomato soup with tomatoes and olive oil",
                "auto_save": True,
            },
        )
    assert r.status_code == 200
    body = r.json()
    assert body["extracted"]["title"] == "Classic Tomato Soup"
    # recipe should be created
    assert body["recipe"] is not None
    assert body["recipe"]["title"] == "Classic Tomato Soup"
    assert "id" in body["recipe"]


def test_parse_text_validation_error(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    from app.services import ExtractionValidationError

    with _mock_service_extract(
        side_effect=ExtractionValidationError("missing required fields: {'title'}"),
    ):
        r = client.post(
            f"{settings.API_V1_STR}/recipes/parse/text",
            headers=superuser_token_headers,
            json={"text": "Some random text without a real recipe in it at all"},
        )
    assert r.status_code == 422
    assert "missing required fields" in r.json()["detail"]


def test_parse_text_upstream_error(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    with _mock_service_extract(side_effect=RuntimeError("Mistral API unreachable")):
        r = client.post(
            f"{settings.API_V1_STR}/recipes/parse/text",
            headers=superuser_token_headers,
            json={
                "text": "Some random text that triggers an API failure from Mistral side"
            },
        )
    assert r.status_code == 502
    assert "Extraction failed" in r.json()["detail"]


def test_parse_text_too_short(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.post(
        f"{settings.API_V1_STR}/recipes/parse/text",
        headers=superuser_token_headers,
        json={"text": "short"},
    )
    assert r.status_code == 422  # validation: min_length=10


def test_parse_text_requires_auth(client: TestClient) -> None:
    r = client.post(
        f"{settings.API_V1_STR}/recipes/parse/text",
        json={"text": "Here is a recipe for tomato soup with tomatoes and olive oil"},
    )
    assert r.status_code == 401
