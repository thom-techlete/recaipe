"""Tests for RecipeExtractionService."""

from unittest.mock import AsyncMock

import pytest
from sqlmodel import Session

from app.services.recipe_extraction import (
    ExtractionValidationError,
    RecipeExtractionService,
)

# ---------------------------------------------------------------------------
# Sample Mistral responses
# ---------------------------------------------------------------------------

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
        {"ingredient_name": "olive oil", "quantity": 2, "unit": "tbsp", "notes": None},
    ],
    "instructions": [
        {
            "step_number": 1,
            "instruction_text": "Dice the tomatoes",
            "duration_minutes": 5,
        },
        {
            "step_number": 2,
            "instruction_text": "Cook in olive oil for 25 min",
            "duration_minutes": 25,
        },
    ],
}

VALID_EXTRACTION_ALT_KEYS = {
    "title": "Pasta",
    "ingredients": [
        {"name": "pasta", "quantity": 200, "unit": "g"},
    ],
    "instructions": [
        {"step": 1, "text": "Boil pasta"},
    ],
}


def _make_service(extract_return: dict | None = None) -> RecipeExtractionService:
    """Create a service with a mocked Mistral client."""
    mock_client = AsyncMock()
    mock_client.extract_from_text = AsyncMock(
        return_value=extract_return or VALID_EXTRACTION
    )
    return RecipeExtractionService(mock_client)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_extract_from_text_success(db: Session) -> None:
    service = _make_service()
    result = await service.extract_from_text(session=db, text="Make tomato soup")

    assert result["title"] == "Classic Tomato Soup"
    assert len(result["ingredients"]) == 2
    assert len(result["instructions"]) == 2
    assert result["source_type"] == "text"
    # Verify normalisation added sequence_order
    assert result["ingredients"][0]["sequence_order"] == 1


@pytest.mark.anyio
async def test_extract_from_text_cache_hit(db: Session) -> None:
    """Second call with the same text should return cached data without calling Mistral."""
    service = _make_service()
    text = "Unique text for cache test 12345"

    result1 = await service.extract_from_text(session=db, text=text)
    result2 = await service.extract_from_text(session=db, text=text)

    assert result1 == result2
    # Mistral should only have been called once
    service.mistral.extract_from_text.assert_awaited_once()


@pytest.mark.anyio
async def test_extract_from_text_alt_keys(db: Session) -> None:
    """Service should handle alternate key names from Mistral (name vs ingredient_name)."""
    service = _make_service(VALID_EXTRACTION_ALT_KEYS)
    result = await service.extract_from_text(session=db, text="Pasta recipe alt keys")

    assert result["title"] == "Pasta"
    assert result["ingredients"][0]["ingredient_name"] == "pasta"
    assert result["instructions"][0]["instruction_text"] == "Boil pasta"


@pytest.mark.anyio
async def test_extract_from_text_missing_title(db: Session) -> None:
    """Validation should fail when required fields are missing."""
    service = _make_service(
        {"ingredients": [{"name": "x"}], "instructions": [{"step": 1, "text": "y"}]}
    )
    with pytest.raises(ExtractionValidationError, match="missing required fields"):
        await service.extract_from_text(session=db, text="Missing title text")


@pytest.mark.anyio
async def test_extract_from_text_empty_ingredients(db: Session) -> None:
    service = _make_service(
        {
            "title": "Empty",
            "ingredients": [],
            "instructions": [{"step": 1, "text": "y"}],
        }
    )
    with pytest.raises(ExtractionValidationError, match="at least one ingredient"):
        await service.extract_from_text(session=db, text="Empty ingredients text")


@pytest.mark.anyio
async def test_extract_from_text_empty_instructions(db: Session) -> None:
    service = _make_service(
        {"title": "Empty", "ingredients": [{"name": "x"}], "instructions": []}
    )
    with pytest.raises(ExtractionValidationError, match="at least one instruction"):
        await service.extract_from_text(session=db, text="Empty instructions text")


@pytest.mark.anyio
async def test_hash_input_deterministic() -> None:
    h1 = RecipeExtractionService._hash_input("hello")
    h2 = RecipeExtractionService._hash_input("hello")
    h3 = RecipeExtractionService._hash_input("world")
    assert h1 == h2
    assert h1 != h3


@pytest.mark.anyio
async def test_normalise_defaults() -> None:
    raw = {
        "title": "Defaults",
        "ingredients": [{"name": "flour"}],
        "instructions": [{"step": 1, "text": "Mix"}],
    }
    result = RecipeExtractionService._normalise_to_recipe_create(raw)
    assert result["title"] == "Defaults"
    assert result["source_type"] == "text"
    assert result["ingredients"][0]["ingredient_name"] == "flour"
    assert result["instructions"][0]["step_number"] == 1
    assert result["instructions"][0]["instruction_text"] == "Mix"
