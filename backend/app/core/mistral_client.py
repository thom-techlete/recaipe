"""
Mistral API client scaffold for RecAIPe.

This module provides the interface for LLM-based recipe extraction,
ingredient normalization, and meal planning. For Phase 1, all methods
raise NotImplementedError — real Mistral calls will be added in Phase 2+.

Usage in tests: mock this client entirely (no real API calls in CI).
See docs/MISTRAL_INTEGRATION.md for prompt templates and patterns.
"""

import json
import logging

logger = logging.getLogger(__name__)


class MistralRecipeExtractorClient:
    """Wrapper around Mistral API for recipe-related tasks."""

    def __init__(self, api_key: str, model: str = "mistral-large"):
        self.api_key = api_key
        self.model = model
        # Real client will be initialised here once mistralai is installed:
        # from mistralai.client import MistralClient
        # self.client = MistralClient(api_key=api_key)

    async def extract_from_text(self, text: str) -> dict:
        """Extract structured recipe data from plain text.

        Returns a dict matching the RecipeCreate schema.
        """
        raise NotImplementedError(
            "Text extraction via Mistral is not implemented yet (Phase 2)"
        )

    async def extract_from_html(self, html: str, url: str) -> dict:
        """Extract recipe from HTML content of a web page."""
        raise NotImplementedError(
            "HTML extraction via Mistral is not implemented yet (Phase 3)"
        )

    async def extract_from_image(
        self, image_base64: str, image_type: str = "jpeg"
    ) -> dict:
        """Extract recipe from a cookbook image using Mistral Vision/OCR."""
        raise NotImplementedError(
            "Image OCR extraction is not implemented yet (Phase 5)"
        )

    async def normalize_ingredient(self, ingredient_text: str) -> dict:
        """Normalize a free-text ingredient string to structured data."""
        raise NotImplementedError(
            "Ingredient normalization is not implemented yet (Phase 6)"
        )

    async def generate_meal_plan(
        self, preferences: dict, recipes: list
    ) -> dict:
        """Generate a 7-day meal plan based on user preferences."""
        raise NotImplementedError(
            "Meal plan generation is not implemented yet (Phase 8)"
        )
