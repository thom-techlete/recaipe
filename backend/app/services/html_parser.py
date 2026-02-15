"""Utilities for extracting structured recipe data from HTML.

Supports two strategies:
1. **JSON-LD** – parse ``<script type="application/ld+json">`` blocks that
   contain schema.org ``Recipe`` objects.
2. **Fallback** – strip the HTML to its essential text and delegate to
   the Mistral client for LLM-based extraction.
"""

from __future__ import annotations

import json
import logging
import re
from html.parser import HTMLParser

logger = logging.getLogger(__name__)

# Tags whose content is never useful for recipe extraction
_SKIP_TAGS = frozenset(
    {"script", "style", "noscript", "svg", "path", "iframe", "head", "meta", "link"}
)

# Maximum characters of stripped text we send to Mistral (keeps token budget sane)
MAX_TEXT_LENGTH = 12_000


# ---------------------------------------------------------------------------
# JSON-LD extraction
# ---------------------------------------------------------------------------


def extract_jsonld_recipes(html: str) -> list[dict]:
    """Return all schema.org Recipe objects found in JSON-LD blocks.

    Handles both top-level objects and ``@graph`` arrays.  Returns a
    (possibly empty) list of raw JSON dicts.
    """
    results: list[dict] = []
    # Regex to grab all <script type="application/ld+json">…</script> blocks
    pattern = re.compile(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        re.DOTALL | re.IGNORECASE,
    )
    for match in pattern.finditer(html):
        try:
            data = json.loads(match.group(1))
        except (json.JSONDecodeError, ValueError):
            continue
        _collect_recipes(data, results)
    return results


def _collect_recipes(data: dict | list, out: list[dict]) -> None:
    """Recursively walk JSON-LD structures to find Recipe objects."""
    if isinstance(data, list):
        for item in data:
            _collect_recipes(item, out)
        return
    if not isinstance(data, dict):
        return
    # Check @type — can be a string or a list
    schema_type = data.get("@type", "")
    if isinstance(schema_type, list):
        types = [t.lower() for t in schema_type]
    else:
        types = [schema_type.lower()]
    if "recipe" in types:
        out.append(data)
    # Recurse into @graph
    if "@graph" in data:
        _collect_recipes(data["@graph"], out)


def normalise_jsonld_recipe(ld: dict) -> dict:
    """Convert a schema.org Recipe JSON-LD dict to our internal format.

    The returned dict matches the shape expected by
    ``RecipeExtractionService._normalise_to_recipe_create``.
    """
    title = ld.get("name", "Untitled Recipe")
    description = ld.get("description")

    # Parse times (ISO 8601 durations like "PT30M")
    prep_time = _parse_iso_duration(ld.get("prepTime"))
    cook_time = _parse_iso_duration(ld.get("cookTime"))
    total_time = _parse_iso_duration(ld.get("totalTime"))
    if prep_time is None and cook_time is None and total_time:
        # Heuristic: split total time 30% prep / 70% cook
        prep_time = round(total_time * 0.3)
        cook_time = total_time - prep_time

    servings = _parse_yield(ld.get("recipeYield"))

    cuisine_raw = ld.get("recipeCuisine")
    cuisine_tags = _to_list(cuisine_raw) if cuisine_raw else []

    category_raw = ld.get("recipeCategory")
    dietary_raw = ld.get("suitableForDiet")
    dietary_tags = _to_list(dietary_raw) if dietary_raw else []
    # Some sites put dietary info in recipeCategory
    if category_raw:
        for cat in _to_list(category_raw):
            low = cat.lower()
            if any(
                kw in low
                for kw in ("vegan", "vegetarian", "gluten", "dairy", "keto", "paleo")
            ):
                dietary_tags.append(low)

    # Ingredients
    ingredients = []
    for ing in _to_list(ld.get("recipeIngredient", [])):
        ingredients.append(
            {
                "ingredient_name": str(ing).strip(),
                "quantity": None,
                "unit": None,
                "notes": None,
            }
        )

    # Instructions
    instructions = _parse_instructions(ld.get("recipeInstructions", []))

    return {
        "title": title,
        "description": description if isinstance(description, str) else None,
        "servings": servings,
        "preparation_time_minutes": prep_time,
        "cooking_time_minutes": cook_time,
        "difficulty_level": None,
        "cuisine_tags": cuisine_tags,
        "dietary_tags": dietary_tags,
        "ingredients": ingredients,
        "instructions": instructions,
    }


# ---------------------------------------------------------------------------
# HTML → plain-text stripping
# ---------------------------------------------------------------------------


class _TextExtractor(HTMLParser):
    """Minimal HTML→text converter that skips non-content tags."""

    def __init__(self) -> None:
        super().__init__()
        self._pieces: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in _SKIP_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in _SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            text = data.strip()
            if text:
                self._pieces.append(text)

    def get_text(self) -> str:
        return "\n".join(self._pieces)


def html_to_text(html: str, max_length: int = MAX_TEXT_LENGTH) -> str:
    """Strip HTML tags and return visible text content, capped at *max_length*."""
    extractor = _TextExtractor()
    extractor.feed(html)
    text = extractor.get_text()
    if len(text) > max_length:
        text = text[:max_length] + "\n[…truncated]"
    return text


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_ISO_DURATION_RE = re.compile(
    r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", re.IGNORECASE
)


def _parse_iso_duration(value: str | None) -> int | None:
    """Parse an ISO 8601 duration like 'PT30M' into total minutes."""
    if not value:
        return None
    m = _ISO_DURATION_RE.match(str(value).strip())
    if not m:
        return None
    days = int(m.group(1) or 0)
    hours = int(m.group(2) or 0)
    mins = int(m.group(3) or 0)
    secs = int(m.group(4) or 0)
    total = days * 24 * 60 + hours * 60 + mins + (1 if secs >= 30 else 0)
    return total if total > 0 else None


def _parse_yield(value: str | list | int | None) -> int | None:
    """Extract an integer serving count from schema.org recipeYield."""
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, list):
        value = value[0] if value else None
    if value is None:
        return None
    # Try to grab the first integer from the string
    m = re.search(r"\d+", str(value))
    return int(m.group()) if m else None


def _to_list(value: str | list | None) -> list[str]:
    """Ensure *value* is a list of strings."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value]


def _parse_instructions(raw: str | list) -> list[dict]:
    """Parse schema.org recipeInstructions into our internal format.

    Handles:
    - Plain string (single block of text)
    - List of strings
    - List of HowToStep / HowToSection objects
    """
    if isinstance(raw, str):
        return [
            {
                "step_number": 1,
                "instruction_text": raw.strip(),
                "duration_minutes": None,
            }
        ]

    steps: list[dict] = []
    counter = 0
    for item in raw:
        if isinstance(item, str):
            counter += 1
            steps.append(
                {
                    "step_number": counter,
                    "instruction_text": item.strip(),
                    "duration_minutes": None,
                }
            )
        elif isinstance(item, dict):
            item_type = item.get("@type", "").lower()
            if item_type == "howtosection":
                # Recurse into section items
                for sub in _parse_instructions(item.get("itemListElement", [])):
                    counter += 1
                    sub["step_number"] = counter
                    steps.append(sub)
            else:
                # HowToStep or generic dict
                counter += 1
                text = item.get("text", item.get("name", ""))
                steps.append(
                    {
                        "step_number": counter,
                        "instruction_text": str(text).strip(),
                        "duration_minutes": None,
                    }
                )
    return steps
