# Mistral Integration Guide

**Last Updated:** 2026-02-15

## Overview

RecAIPe uses Mistral's API for three main capabilities:

1. **Recipe Extraction** - Parse recipes from text, HTML, video transcripts
2. **Ingredient Normalization** - Standardize ingredient names and quantities
3. **Meal Planning** - Generate personalized weekly meal plans
4. **OCR** - Extract text from images (cookbooks, food photos)

---

## Setup

### Environment Configuration

Add to `.env` file:

```bash
# Mistral API
MISTRAL_API_KEY=your_api_key_here
MISTRAL_MODEL=mistral-large  # or mistral-medium for cost-saving
MISTRAL_OCR_MODEL=pixtral   # Vision model for OCR
```

### Installation

```bash
pip install mistralai
```

### API Key Generation

1. Go to https://console.mistral.ai
2. Create account/login
3. Generate API key
4. Add to `.env`

---

## Implementation Structure

### Core Client Class

```python
# backend/app/core/mistral_client.py

from mistralai.client import MistralClient
from mistralai.models.chat_message import ChatMessage
from pydantic import BaseModel
import json
import logging

logger = logging.getLogger(__name__)

class MistralRecipeExtractorClient:
    def __init__(self, api_key: str, model: str = "mistral-large"):
        self.client = MistralClient(api_key=api_key)
        self.model = model
    
    async def extract_from_text(self, text: str) -> dict:
        """Extract recipe structured data from plain text"""
        prompt = self._build_text_extraction_prompt(text)
        return await self._call_mistral(prompt)
    
    async def extract_from_html(self, html: str, url: str) -> dict:
        """Extract recipe from website HTML"""
        prompt = self._build_html_extraction_prompt(html, url)
        return await self._call_mistral(prompt)
    
    async def extract_from_image(self, image_base64: str, image_type: str) -> dict:
        """Extract recipe from cookbook image using vision"""
        prompt = self._build_image_extraction_prompt()
        return await self._call_mistral_vision(prompt, image_base64, image_type)
    
    async def normalize_ingredient(self, ingredient_text: str) -> dict:
        """Normalize ingredient to standard format"""
        prompt = self._build_ingredient_normalization_prompt(ingredient_text)
        result = await self._call_mistral(prompt)
        return result
    
    async def generate_meal_plan(self, preferences: dict, recipes: list) -> dict:
        """Generate 7-day meal plan based on preferences and available recipes"""
        prompt = self._build_meal_plan_prompt(preferences, recipes)
        return await self._call_mistral(prompt)
    
    def _build_text_extraction_prompt(self, text: str) -> str:
        return f"""You are a recipe extraction expert. Extract recipe information from the following text:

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
      "name": "string (e.g., 'olive oil')",
      "quantity": number,
      "unit": "string (e.g., 'ml', 'cup', 'g', 'pieces')",
      "notes": "string (optional preparation notes)"
    }}
  ],
  "instructions": [
    {{
      "step": number (1-indexed),
      "text": "string (instruction text)",
      "duration_minutes": number (optional, if specified)
    }}
  ]
}}

Rules:
- Extract ALL ingredients even if quantities/units are unclear
- Use standard metric units when possible
- If a value is unknown, use reasonable defaults
- Ensure the JSON is valid and parseable
- Do not include any text before or after the JSON"""
    
    def _build_html_extraction_prompt(self, html: str, url: str) -> str:
        return f"""You are a recipe extraction expert. Extract recipe information from website HTML.

WEBSITE: {url}

HTML CONTENT:
{html[:5000]}  # Truncate to avoid token limits

Extract recipe JSON. Use schema.org Recipe markup if present, otherwise infer from content.

Return ONLY valid JSON (no markdown) with this structure:
{{
  "title": "string",
  "description": "string",
  "servings": number,
  "preparation_time_minutes": number,
  "cooking_time_minutes": number,
  "difficulty_level": "easy|medium|hard",
  "cuisine_tags": ["string"],
  "dietary_tags": ["string"],
  "ingredients": [
    {{"name": "string", "quantity": number, "unit": "string", "notes": "string"}}
  ],
  "instructions": [
    {{"step": number, "text": "string", "duration_minutes": number}}
  ]
}}"""
    
    def _build_image_extraction_prompt(self) -> str:
        return """You are a recipe extraction expert. Extract recipe information from the cookbook image.

Analyze the image and extract recipe details.

Return ONLY valid JSON with this structure:
{
  "title": "string",
  "description": "string",
  "servings": number,
  "preparation_time_minutes": number,
  "cooking_time_minutes": number,
  "difficulty_level": "easy|medium|hard",
  "cuisine_tags": ["string"],
  "dietary_tags": ["string"],
  "ingredients": [
    {"name": "string", "quantity": number, "unit": "string", "notes": "string"}
  ],
  "instructions": [
    {"step": number, "text": "string", "duration_minutes": number}
  ],
  "ocr_confidence": "high|medium|low (how confident in OCR accuracy)"
}"""
    
    def _build_ingredient_normalization_prompt(self, ingredient_text: str) -> str:
        return f"""Normalize this ingredient to standard format:

INPUT: {ingredient_text}

Return ONLY valid JSON:
{{
  "normalized_name": "string (standard ingredient name, e.g., 'olive oil')",
  "category": "string (produce|dairy|meat|pantry|spice)",
  "quantity": number,
  "unit": "string (g|ml|cup|tbsp|tsp|piece|lb|oz)",
  "notes": "string (optional preparation notes)"
}}"""
    
    def _build_meal_plan_prompt(self, preferences: dict, recipes: list) -> str:
        recipes_list = "\n".join([
            f"- {r['title']} (serves {r.get('servings', 4)}, {r.get('cooking_time_minutes', 0)} min)"
            for r in recipes[:20]  # Limit to avoid token overflow
        ])
        
        return f"""You are a meal planning expert. Generate a 7-day meal plan.

USER PREFERENCES:
- Dietary restrictions: {', '.join(preferences.get('dietary_restrictions', ['none']))}
- Allergies: {', '.join(preferences.get('allergies', ['none']))}
- Preferred cuisines: {', '.join(preferences.get('preferred_cuisines', ['any']))}
- Max cook time: {preferences.get('max_cook_time_minutes', 60)} minutes
- Number of people: {preferences.get('num_servings', 2)}

AVAILABLE RECIPES:
{recipes_list}

Requirements:
- Generate breakfast, lunch, and dinner for 7 days
- Vary cuisines and ingredients throughout the week
- Avoid repeating same recipe in same week
- Consider cooking time constraints
- Respect all dietary restrictions and allergies
- Use recipes from the available list

Return ONLY valid JSON:
{{
  "meal_plan": [
    {{
      "day": "Monday",
      "breakfast": {{"recipe_id": "string"}},
      "lunch": {{"recipe_id": "string"}},
      "dinner": {{"recipe_id": "string"}}
    }},
    ...
  ],
  "notes": "string (any special notes or substitutions)"
}}"""
    
    async def _call_mistral(self, prompt: str) -> dict:
        """Call Mistral API and return JSON response"""
        try:
            message = ChatMessage(role="user", content=prompt)
            response = self.client.chat(
                model=self.model,
                messages=[message],
                temperature=0.1,  # Low temperature for consistent extraction
                max_tokens=4000
            )
            
            content = response.choices[0].message.content
            
            # Extract JSON from response (handle markdown code blocks if present)
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            result = json.loads(content.strip())
            logger.info(f"Mistral extraction successful: {result.get('title', 'N/A')}")
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Mistral response as JSON: {e}")
            raise ValueError("Invalid response format from Mistral API")
        except Exception as e:
            logger.error(f"Mistral API error: {e}")
            raise
    
    async def _call_mistral_vision(
        self, 
        prompt: str, 
        image_base64: str, 
        image_type: str
    ) -> dict:
        """Call Mistral Vision API for image analysis"""
        try:
            # Format: data:image/jpeg;base64,{image_base64}
            image_url = f"data:image/{image_type};base64,{image_base64}"
            
            message = ChatMessage(
                role="user",
                content=[
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": image_url}
                ]
            )
            
            response = self.client.chat(
                model="pixtral",  # Vision model
                messages=[message],
                temperature=0.1,
                max_tokens=4000
            )
            
            content = response.choices[0].message.content
            
            # Clean up markdown if present
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            result = json.loads(content.strip())
            logger.info("Mistral Vision extraction successful")
            return result
            
        except Exception as e:
            logger.error(f"Mistral Vision API error: {e}")
            raise
```

---

## Integration in Services

### RecipeExtractionService

```python
# backend/app/services/recipe_extraction.py

from app.core.mistral_client import MistralRecipeExtractorClient
from app.core.cache import ExtractionCacheService
import hashlib

class RecipeExtractionService:
    def __init__(self, mistral_client: MistralRecipeExtractorClient):
        self.mistral = mistral_client
        self.cache = ExtractionCacheService()
    
    async def extract_from_text(self, text: str) -> dict:
        # Check cache first
        cache_key = self._hash_input(text)
        cached = self.cache.get(cache_key, "text")
        if cached:
            return cached
        
        # Extract from Mistral
        result = await self.mistral.extract_from_text(text)
        
        # Normalize ingredients
        result = await self._normalize_ingredients(result)
        
        # Cache result
        self.cache.set(cache_key, "text", result)
        
        return result
    
    async def extract_from_url(self, url: str) -> dict:
        cache_key = self._hash_input(url)
        cached = self.cache.get(cache_key, "url")
        if cached:
            return cached
        
        # Try to fetch and parse
        html = await self._fetch_url(url)
        result = await self.mistral.extract_from_html(html, url)
        result = await self._normalize_ingredients(result)
        self.cache.set(cache_key, "url", result)
        
        return result
    
    async def extract_from_image(self, image_bytes: bytes) -> dict:
        # Convert to base64
        import base64
        image_b64 = base64.b64encode(image_bytes).decode()
        
        result = await self.mistral.extract_from_image(
            image_b64, 
            image_type="jpeg"
        )
        result = await self._normalize_ingredients(result)
        
        return result
    
    async def _normalize_ingredients(self, recipe_data: dict) -> dict:
        """Normalize each ingredient in recipe"""
        normalized = []
        for ingredient in recipe_data.get("ingredients", []):
            norm = await self.mistral.normalize_ingredient(
                f"{ingredient.get('quantity', '')} {ingredient.get('unit', '')} {ingredient.get('name', '')}"
            )
            normalized.append(norm)
        
        recipe_data["ingredients"] = normalized
        return recipe_data
    
    def _hash_input(self, input_text: str) -> str:
        return hashlib.sha256(input_text.encode()).hexdigest()
```

---

## Prompt Engineering Best Practices

### Temperature Settings

- **Text Extraction**: 0.1 (deterministic, consistent extraction)
- **Meal Planning**: 0.3 (some creativity, varied suggestions)
- **OCR**: 0.1 (maximize accuracy for text recognition)

### Token Management

Keep in mind Mistral API token limits:

- **Short prompts**: ~500 tokens
- **Large HTML**: ~2000 tokens (truncate if needed)
- **Response budget**: 4000 tokens max

### Structured Output

Always request JSON response to ensure:
- Consistent field names
- Proper type validation
- Easy frontend consumption

---

## Error Handling

### Common Errors & Fixes

**1. Rate Limiting (429 errors)**
```python
import asyncio
import random

async def call_mistral_with_retry(func, max_retries=3):
    for attempt in range(max_retries):
        try:
            return await func()
        except MistralAPIError as e:
            if e.status_code == 429:  # Rate limited
                wait_time = 2 ** attempt + random.uniform(0, 1)
                logger.warning(f"Rate limited, retrying in {wait_time}s")
                await asyncio.sleep(wait_time)
            else:
                raise
```

**2. Invalid JSON Response**
```python
# Clean up markdown code blocks
if "```" in response:
    response = response.split("```")[1]
    if response.startswith("json"):
        response = response[4:]
    response = response.split("```")[0]

# Parse with error handling
try:
    data = json.loads(response)
except json.JSONDecodeError:
    # Return partial data or ask user to manually enter
    raise ValueError("Failed to extract recipe data")
```

**3. Missing Required Fields**
```python
def validate_extraction(data: dict) -> bool:
    required_fields = ["title", "ingredients", "instructions"]
    if not all(f in data for f in required_fields):
        raise ValueError(f"Missing required fields")
    
    if not data["ingredients"]:
        raise ValueError("Recipe must have at least one ingredient")
    
    if not data["instructions"]:
        raise ValueError("Recipe must have at least one instruction")
    
    return True
```

---

## Cost Optimization

### Strategy

1. **Use Extraction Cache**
   - Store results of previous extractions
   - Avoid re-parsing same URL multiple times
   - TTL: 90 days (refresh when URL is fresh)

2. **Model Selection**
   - Use `mistral-medium` for simple tasks (~cheaper)
   - Use `mistral-large` for complex extraction (~more accurate)

3. **Batch Operations**
   - Generate multiple meals in single prompt (saves tokens)
   - Normalize multiple ingredients in one call

4. **User Rate Limiting**
   - Max 10 extractions per user per day (free tier)
   - Max 100 per day (premium tier)

### Estimated Costs (Feb 2026)

- **Text Extraction**: ~0.50 tokens = $0.00015 per recipe
- **URL Extraction**: ~1500 tokens = $0.0045 per recipe
- **Meal Planning**: ~2000 tokens = $0.006 per plan
- **Image OCR**: ~1500 tokens = $0.0045 per image

**Example:** 1000 recipes per month = ~$5-10 depending on types

---

## Testing Mistral Integration

### Unit Tests

```python
import pytest
from unittest.mock import patch, AsyncMock

@pytest.mark.asyncio
async def test_extract_from_text():
    mock_client = AsyncMock()
    mock_client.chat.return_value.choices[0].message.content = '{"title": "Test Recipe", ...}'
    
    service = RecipeExtractionService(mock_client)
    result = await service.extract_from_text("1 cup flour, 2 eggs, bake at 350F")
    
    assert result["title"] == "Test Recipe"
    assert mock_client.chat.called

@pytest.mark.asyncio
async def test_extraction_cache():
    service = RecipeExtractionService(mock_client)
    
    # First call hits Mistral
    result1 = await service.extract_from_text("same text")
    assert mock_client.chat.call_count == 1
    
    # Second call uses cache
    result2 = await service.extract_from_text("same text")
    assert mock_client.chat.call_count == 1  # No additional call
    assert result1 == result2
```

### Integration Tests

```python
@pytest.mark.asyncio
async def test_full_extraction_flow(test_client):
    response = test_client.post(
        "/api/v1/recipes/parse/text",
        json={"text": "Real recipe text..."}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["title"]
    assert data["ingredients"]
    assert data["instructions"]
```

---

## Monitoring & Logging

### Log Important Events

```python
logger.info(
    "Recipe extraction started",
    extra={
        "user_id": user.id,
        "extraction_type": "url",
        "url": url[:50]  # Truncate for privacy
    }
)

logger.error(
    "Mistral API call failed",
    extra={
        "error_code": e.status_code,
        "retry_count": retry_count
    }
)
```

### Metrics to Track

- Extraction success rate
- Average response time per method
- Cache hit rate
- Cost per extraction type
- Error rates by type

---

## Related Documents

- [ROADMAP.md](ROADMAP.md) - Implementation phases
- [ARCHITECTURE.md](ARCHITECTURE.md) - System design
- [RECIPE_EXTRACTION.md](RECIPE_EXTRACTION.md) - Detailed extraction logic
