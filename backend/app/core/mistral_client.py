"""
Mistral API client for RecAIPe.

This module provides the interface for LLM-based recipe extraction,
ingredient normalization, and meal planning.

Usage in tests: mock this client entirely (no real API calls in CI).
See docs/MISTRAL_INTEGRATION.md for prompt templates and patterns.
"""

from __future__ import annotations

import json
import logging

logger = logging.getLogger(__name__)

# Text-extraction prompt template used in Phase 2
TEXT_EXTRACTION_PROMPT = """You are a recipe extraction expert. Extract recipe information from the following text:

RECIPE TEXT:
{text}

Extract and return ONLY valid JSON (no markdown, no code blocks) with this exact structure:
{{
  "title": "string (recipe name)",
  "description": "string (optional brief description)",
  "servings": number (servings, default 4 if not specified),
  "preparation_time_minutes": number (prep time, default 0 if not specified),
  "cooking_time_minutes": number (cook time, default 0 if not specified),
  "difficulty_level": "easy|medium|hard",
  "cuisine_tags": ["string"] (e.g., ["italian", "mediterranean"]),
  "dietary_tags": ["string"] (e.g., ["vegetarian", "gluten-free"]),
  "ingredients": [
    {{
      "ingredient_name": "string (e.g., 'olive oil')",
      "quantity": number,
      "unit": "string (e.g., 'ml', 'cup', 'g', 'pieces')",
      "notes": "string (optional preparation notes)"
    }}
  ],
  "instructions": [
    {{
      "step_number": number (1-indexed),
      "instruction_text": "string (instruction text)",
      "duration_minutes": number (optional, 0 if not specified)
    }}
  ]
}}

Rules:
- Extract ALL ingredients even if quantities/units are unclear
- Use standard metric units when possible
- If a value is unknown, use reasonable defaults
- Ensure the JSON is valid and parseable
- Do not include any text before or after the JSON"""


def _clean_json_response(content: str) -> dict:
    """Strip markdown fences and parse JSON from an LLM response."""
    text = content.strip()
    if "```json" in text:
        text = text.split("```json", 1)[1].split("```", 1)[0]
    elif "```" in text:
        text = text.split("```", 1)[1].split("```", 1)[0]
    return json.loads(text.strip())


class MistralRecipeExtractorClient:
    """Wrapper around Mistral API for recipe-related tasks."""

    def __init__(self, api_key: str, model: str = "mistral-large"):
        self.api_key = api_key
        self.model = model
        self._client = None  # lazily initialised

    def _get_client(self):  # pragma: no cover – tested via integration
        """Lazily create the Mistral client on first use."""
        if self._client is None:
            try:
                from mistralai import Mistral

                self._client = Mistral(api_key=self.api_key)
            except ImportError:
                raise ImportError(
                    "Install the 'mistralai' package to use Mistral features: "
                    "pip install mistralai"
                )
        return self._client

    async def extract_from_text(self, text: str) -> dict:
        """Extract structured recipe data from plain text.

        Returns a dict matching the RecipeCreate schema.
        """
        prompt = TEXT_EXTRACTION_PROMPT.format(text=text)
        client = self._get_client()
        response = await client.chat.complete_async(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=4000,
        )
        content = response.choices[0].message.content
        result = _clean_json_response(content)
        logger.info("Text extraction successful: %s", result.get("title", "N/A"))
        return result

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

    async def generate_meal_plan(self, preferences: dict, recipes: list) -> dict:
        """Generate a 7-day meal plan based on user preferences."""
        raise NotImplementedError(
            "Meal plan generation is not implemented yet (Phase 8)"
        )
