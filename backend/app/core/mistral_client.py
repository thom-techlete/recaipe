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

# JSON schema for structured recipe extraction output
RECIPE_EXTRACTION_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "RecipeExtraction",
        "description": "Structured recipe data extracted from text",
        "strict": True,
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "title": {
                    "type": "string",
                    "description": "The name of the recipe",
                },
                "description": {
                    "type": ["string", "null"],
                    "description": "Brief description of the recipe",
                },
                "servings": {
                    "type": ["integer", "null"],
                    "description": "Number of servings (default 4 if not specified)",
                },
                "preparation_time_minutes": {
                    "type": ["integer", "null"],
                    "description": "Preparation time in minutes (0 if not specified)",
                },
                "cooking_time_minutes": {
                    "type": ["integer", "null"],
                    "description": "Cooking time in minutes (0 if not specified)",
                },
                "difficulty_level": {
                    "type": ["string", "null"],
                    "enum": ["easy", "medium", "hard", None],
                    "description": "Recipe difficulty level",
                },
                "cuisine_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Cuisine types (e.g., italian, mexican, asian)",
                },
                "dietary_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Dietary attributes (e.g., vegetarian, vegan, gluten-free)",
                },
                "ingredients": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "ingredient_name": {
                                "type": "string",
                                "description": "Name of the ingredient (e.g., 'olive oil')",
                            },
                            "quantity": {
                                "type": ["number", "null"],
                                "description": "Quantity of ingredient",
                            },
                            "unit": {
                                "type": ["string", "null"],
                                "description": "Unit of measurement (e.g., 'ml', 'cup', 'g', 'pieces')",
                            },
                            "notes": {
                                "type": ["string", "null"],
                                "description": "Preparation notes or special instructions",
                            },
                        },
                        "required": ["ingredient_name"],
                    },
                    "description": "List of recipe ingredients with quantities",
                },
                "instructions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "step_number": {
                                "type": "integer",
                                "description": "Sequential step number (1-indexed)",
                            },
                            "instruction_text": {
                                "type": "string",
                                "description": "Detailed instruction for this step",
                            },
                            "duration_minutes": {
                                "type": ["integer", "null"],
                                "description": "Time required for this step in minutes (0 if not specified)",
                            },
                        },
                        "required": ["step_number", "instruction_text"],
                    },
                    "description": "List of cooking instructions in sequential order",
                },
            },
            "required": ["title", "ingredients", "instructions"],
        },
    },
}

# Optimized prompt for text-based recipe extraction
TEXT_EXTRACTION_PROMPT = """You are an expert recipe extraction assistant. Your task is to analyze the provided text and extract all recipe information with high accuracy and completeness.

RECIPE TEXT:
{text}

EXTRACTION INSTRUCTIONS:

1. TITLE & METADATA:
   - Extract the recipe name as the title
   - Identify the cuisine type(s) from context or dish name (e.g., "Pasta Carbonara" → italian)
   - Determine difficulty level based on technique complexity and number of steps
   - Note any dietary attributes (vegetarian, vegan, gluten-free, dairy-free, etc.)

2. SERVINGS & TIME:
   - Extract serving size (default to 4 if not mentioned)
   - Separate preparation time from cooking time when both are specified
   - If only total time is given, allocate reasonably between prep and cook time
   - Use 0 for times that are not specified or unclear

3. INGREDIENTS:
   - Extract EVERY ingredient mentioned, including garnishes and optional items
   - Parse quantities as numbers (convert fractions: 1/2 → 0.5, 1/4 → 0.25)
   - Standardize units to metric when possible (cups → ml, oz → g)
   - Preserve preparation notes (e.g., "diced", "room temperature", "fresh")
   - List ingredients in the order they appear in the source text

4. INSTRUCTIONS:
   - Break down the recipe into clear, sequential steps
   - Number steps starting from 1
   - Each step should describe one distinct cooking action or phase
   - Extract timing information for individual steps when specified
   - Preserve important details like temperatures, techniques, and visual cues

5. QUALITY GUIDELINES:
   - Be thorough: extract all details, even if some values are uncertain
   - Use null for truly missing information rather than inventing values
   - Maintain consistency in terminology (e.g., always use "olive oil" not "oil, olive")
   - Preserve the recipe's authenticity and intent
   - For ambiguous quantities, make reasonable assumptions based on typical recipe conventions"""

# Optimized prompt for HTML-based recipe extraction (fallback when no JSON-LD found)
HTML_EXTRACTION_PROMPT = """You are an expert recipe extraction assistant. You are given the visible text content extracted from a web page that contains a recipe. The page URL is provided for additional context.

SOURCE URL: {url}

PAGE CONTENT:
{text}

EXTRACTION INSTRUCTIONS:

1. IDENTIFY THE RECIPE:
   - The page may contain ads, navigation, comments, and other non-recipe content
   - Focus exclusively on the primary recipe content
   - Ignore user comments, related recipe links, and promotional text

2. TITLE & METADATA:
   - Use the recipe's actual name as the title (not the page title or SEO heading)
   - Infer cuisine type(s) from dish name, ingredients, or techniques
   - Assess difficulty based on technique complexity and skill required
   - Identify dietary attributes from ingredients (e.g., no meat → vegetarian)

3. SERVINGS & TIME:
   - Extract serving size (default to 4 if not mentioned)
   - Separate preparation time from cooking time when both are specified
   - If only total time is given, allocate reasonably between prep and cook
   - Use null for times that are not specified

4. INGREDIENTS:
   - Extract EVERY ingredient, including garnishes and optional items
   - Parse quantities as numbers (convert fractions: ½ → 0.5, ¼ → 0.25)
   - Standardize units to metric when possible
   - Preserve preparation notes (e.g., "finely chopped", "room temperature")
   - Maintain the order ingredients appear in the recipe

5. INSTRUCTIONS:
   - Reconstruct clear, sequential steps from the page content
   - Number steps starting from 1
   - Each step should describe one distinct cooking action
   - Extract timing information for individual steps when specified
   - Preserve temperatures, techniques, and visual cues

6. QUALITY GUIDELINES:
   - Be thorough: capture all recipe details from the page
   - Use null for information genuinely not present on the page
   - Do not invent or hallucinate information not in the source text
   - Maintain consistent ingredient naming"""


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
        Uses Mistral's response_format for guaranteed JSON structure.
        """
        prompt = TEXT_EXTRACTION_PROMPT.format(text=text)
        client = self._get_client()
        response = await client.chat.complete_async(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=4000,
            response_format=RECIPE_EXTRACTION_SCHEMA,
        )
        content = response.choices[0].message.content
        result = json.loads(content)
        logger.info("Text extraction successful: %s", result.get("title", "N/A"))
        return result

    async def extract_from_html(self, html_text: str, url: str) -> dict:
        """Extract recipe from stripped HTML text using Mistral.

        *html_text* should already be converted to plain text (see
        ``html_parser.html_to_text``).  The *url* is passed for context.

        Uses Mistral's response_format for guaranteed JSON structure.
        """
        prompt = HTML_EXTRACTION_PROMPT.format(text=html_text, url=url)
        client = self._get_client()
        response = await client.chat.complete_async(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=4000,
            response_format=RECIPE_EXTRACTION_SCHEMA,
        )
        content = response.choices[0].message.content
        result = json.loads(content)
        logger.info("HTML extraction successful: %s", result.get("title", "N/A"))
        return result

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
