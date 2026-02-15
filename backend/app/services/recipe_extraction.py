"""
RecipeExtractionService – orchestrates extraction, caching, and storage.

This service sits between the API route and the Mistral client.
It handles:
 1. Hashing the input to look up cached results.
 2. Calling Mistral (via MistralRecipeExtractorClient) when cache misses.
 3. Validating the extracted data (required fields).
 4. Persisting the cache entry.
"""

from __future__ import annotations

import hashlib
import logging

from sqlmodel import Session

from app import crud
from app.core.mistral_client import MistralRecipeExtractorClient

logger = logging.getLogger(__name__)

REQUIRED_FIELDS = {"title", "ingredients", "instructions"}


class ExtractionValidationError(Exception):
    """Raised when the extracted data fails validation."""


class RecipeExtractionService:
    """Orchestrates recipe extraction from various input formats."""

    def __init__(self, mistral_client: MistralRecipeExtractorClient):
        self.mistral = mistral_client

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def extract_from_text(self, *, session: Session, text: str) -> dict:
        """Extract a recipe from plain text.

        Returns a dict compatible with RecipeCreate.
        Uses ExtractionCache to avoid duplicate Mistral calls.
        """
        source_hash = self._hash_input(text)
        method = "text"

        # 1. Check cache
        cached = crud.get_extraction_cache(
            session=session,
            source_hash=source_hash,
            extraction_method=method,
        )
        if cached and cached.extracted_data:
            logger.info("Cache hit for text extraction (hash=%s)", source_hash[:12])
            return cached.extracted_data

        # 2. Call Mistral
        raw = await self.mistral.extract_from_text(text)

        # 3. Validate
        self._validate_extraction(raw)

        # 4. Normalise into RecipeCreate-compatible shape
        result = self._normalise_to_recipe_create(raw, source_type="text")

        # 5. Cache
        crud.create_extraction_cache(
            session=session,
            source_hash=source_hash,
            extraction_method=method,
            extracted_data=result,
        )

        return result

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _hash_input(text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()

    @staticmethod
    def _validate_extraction(data: dict) -> None:
        missing = REQUIRED_FIELDS - set(data.keys())
        if missing:
            raise ExtractionValidationError(
                f"Extraction result missing required fields: {missing}"
            )
        if not data.get("ingredients"):
            raise ExtractionValidationError(
                "Extraction result must have at least one ingredient"
            )
        if not data.get("instructions"):
            raise ExtractionValidationError(
                "Extraction result must have at least one instruction"
            )

    @staticmethod
    def _normalise_to_recipe_create(raw: dict, source_type: str = "text") -> dict:
        """Map raw Mistral output to a dict that matches RecipeCreate."""
        ingredients = []
        for idx, ing in enumerate(raw.get("ingredients", [])):
            ingredients.append(
                {
                    "ingredient_name": ing.get("ingredient_name", ing.get("name", "")),
                    "quantity": ing.get("quantity"),
                    "unit": ing.get("unit"),
                    "notes": ing.get("notes"),
                    "sequence_order": idx + 1,
                }
            )

        instructions = []
        for inst in raw.get("instructions", []):
            instructions.append(
                {
                    "step_number": inst.get("step_number", inst.get("step", 0)),
                    "instruction_text": inst.get(
                        "instruction_text", inst.get("text", "")
                    ),
                    "duration_minutes": inst.get("duration_minutes"),
                }
            )

        return {
            "title": raw.get("title", "Untitled Recipe"),
            "description": raw.get("description"),
            "servings": raw.get("servings"),
            "preparation_time_minutes": raw.get("preparation_time_minutes"),
            "cooking_time_minutes": raw.get("cooking_time_minutes"),
            "difficulty_level": raw.get("difficulty_level"),
            "cuisine_tags": raw.get("cuisine_tags"),
            "dietary_tags": raw.get("dietary_tags"),
            "source_type": source_type,
            "ingredients": ingredients,
            "instructions": instructions,
        }
