"""Tests for app.services.url_extraction — URL recipe extraction service."""

from unittest.mock import AsyncMock, patch

import pytest
from sqlmodel import Session

from app.services.url_extraction import (
    URLExtractionService,
    URLFetchError,
    URLValidationError,
)

JSONLD_HTML = """
<html><head>
<script type="application/ld+json">
{
  "@type": "Recipe",
  "name": "Test JSON-LD Soup",
  "description": "A soup from structured data",
  "prepTime": "PT10M",
  "cookTime": "PT20M",
  "recipeYield": "4",
  "recipeIngredient": ["2 cups water", "1 onion"],
  "recipeInstructions": [
    {"@type": "HowToStep", "text": "Boil water"},
    {"@type": "HowToStep", "text": "Add onion and simmer"}
  ]
}
</script>
</head><body><h1>Test JSON-LD Soup</h1></body></html>
"""

PLAIN_HTML = """
<html><body>
<h1>Grandma's Secret Stew</h1>
<p>A hearty stew recipe that feeds 6 people. Takes about 45 minutes to cook.</p>
<h2>Ingredients</h2>
<ul>
  <li>500g beef</li>
  <li>3 potatoes</li>
  <li>2 carrots</li>
</ul>
<h2>Instructions</h2>
<ol>
  <li>Cut beef into cubes</li>
  <li>Peel and dice vegetables</li>
  <li>Brown beef in pot</li>
  <li>Add vegetables and water, simmer for 30 minutes</li>
</ol>
</body></html>
"""

MISTRAL_RESPONSE = {
    "title": "Grandma's Secret Stew",
    "description": "A hearty stew",
    "servings": 6,
    "preparation_time_minutes": 15,
    "cooking_time_minutes": 30,
    "difficulty_level": "easy",
    "cuisine_tags": [],
    "dietary_tags": [],
    "ingredients": [
        {"ingredient_name": "beef", "quantity": 500, "unit": "g", "notes": None},
        {"ingredient_name": "potatoes", "quantity": 3, "unit": "pieces", "notes": None},
        {"ingredient_name": "carrots", "quantity": 2, "unit": "pieces", "notes": None},
    ],
    "instructions": [
        {
            "step_number": 1,
            "instruction_text": "Cut beef into cubes",
            "duration_minutes": None,
        },
        {
            "step_number": 2,
            "instruction_text": "Peel and dice vegetables",
            "duration_minutes": None,
        },
        {
            "step_number": 3,
            "instruction_text": "Brown beef in pot",
            "duration_minutes": 5,
        },
        {
            "step_number": 4,
            "instruction_text": "Add vegetables and water, simmer",
            "duration_minutes": 30,
        },
    ],
}


def _make_service(
    html_return: dict | None = None,
) -> URLExtractionService:
    mock_client = AsyncMock()
    mock_client.extract_from_html = AsyncMock(
        return_value=html_return or MISTRAL_RESPONSE
    )
    return URLExtractionService(mock_client)


def _mock_fetch(html: str):
    """Return a patch for _fetch_url that returns the given HTML."""
    return patch.object(
        URLExtractionService,
        "_fetch_url",
        new=AsyncMock(return_value=html),
    )


# ---------------------------------------------------------------------------
# URL validation
# ---------------------------------------------------------------------------


class TestURLValidation:
    def test_valid_https(self) -> None:
        URLExtractionService._validate_url("https://example.com/recipe")

    def test_valid_http(self) -> None:
        URLExtractionService._validate_url("http://example.com/recipe")

    def test_invalid_scheme(self) -> None:
        with pytest.raises(URLValidationError, match="Invalid URL scheme"):
            URLExtractionService._validate_url("ftp://example.com/file")

    def test_blocked_localhost(self) -> None:
        with pytest.raises(URLValidationError, match="Blocked host"):
            URLExtractionService._validate_url("http://localhost:8000/secret")

    def test_blocked_127(self) -> None:
        with pytest.raises(URLValidationError, match="Blocked host"):
            URLExtractionService._validate_url("http://127.0.0.1/admin")

    def test_blocked_private_ip(self) -> None:
        with pytest.raises(URLValidationError, match="Blocked host"):
            URLExtractionService._validate_url("http://192.168.1.1/recipe")

    def test_no_hostname(self) -> None:
        with pytest.raises(URLValidationError, match="no hostname"):
            URLExtractionService._validate_url("https:///no-host")


# ---------------------------------------------------------------------------
# JSON-LD extraction path
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_extract_from_url_jsonld(db: Session) -> None:
    """When JSON-LD is present, should extract without calling Mistral."""
    service = _make_service()

    with _mock_fetch(JSONLD_HTML):
        result = await service.extract_from_url(
            session=db, url="https://example.com/jsonld-recipe"
        )

    assert result["title"] == "Test JSON-LD Soup"
    assert result["source_url"] == "https://example.com/jsonld-recipe"
    assert result["source_type"] == "url"
    assert len(result["ingredients"]) == 2
    assert len(result["instructions"]) == 2
    # Mistral should NOT have been called
    service._mistral.extract_from_html.assert_not_awaited()


# ---------------------------------------------------------------------------
# Mistral fallback path
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_extract_from_url_mistral_fallback(db: Session) -> None:
    """When no JSON-LD is present, should fall back to Mistral."""
    service = _make_service()

    with _mock_fetch(PLAIN_HTML):
        result = await service.extract_from_url(
            session=db, url="https://example.com/plain-recipe"
        )

    assert result["title"] == "Grandma's Secret Stew"
    assert result["source_url"] == "https://example.com/plain-recipe"
    # Mistral SHOULD have been called
    service._mistral.extract_from_html.assert_awaited_once()


# ---------------------------------------------------------------------------
# Cache behaviour
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_extract_from_url_cache_hit(db: Session) -> None:
    """Second call with same URL should return cached data."""
    service = _make_service()
    url = "https://example.com/cached-recipe-test"

    with _mock_fetch(PLAIN_HTML):
        result1 = await service.extract_from_url(session=db, url=url)
        result2 = await service.extract_from_url(session=db, url=url)

    assert result1 == result2
    # Mistral should only be called once
    service._mistral.extract_from_html.assert_awaited_once()


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_extract_from_url_short_content(db: Session) -> None:
    """Pages with very little text should raise ExtractionValidationError."""
    from app.services.recipe_extraction import ExtractionValidationError

    service = _make_service()

    with _mock_fetch("<html><body></body></html>"):
        with pytest.raises(ExtractionValidationError, match="too short"):
            await service.extract_from_url(session=db, url="https://example.com/empty")


@pytest.mark.anyio
async def test_extract_from_url_fetch_timeout(db: Session) -> None:
    """Timeout during fetch should raise URLFetchError."""
    service = _make_service()

    with patch.object(
        URLExtractionService,
        "_fetch_url",
        side_effect=URLFetchError("Request timed out"),
    ):
        with pytest.raises(URLFetchError, match="timed out"):
            await service.extract_from_url(session=db, url="https://example.com/slow")
