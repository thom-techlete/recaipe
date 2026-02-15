"""Tests for app.services.html_parser — JSON-LD extraction and HTML stripping."""

from app.services.html_parser import (
    _parse_instructions,
    _parse_iso_duration,
    _parse_yield,
    extract_jsonld_recipes,
    html_to_text,
    normalise_jsonld_recipe,
)

# ---------------------------------------------------------------------------
# JSON-LD extraction
# ---------------------------------------------------------------------------


class TestExtractJsonldRecipes:
    def test_single_recipe(self) -> None:
        html = """
        <html><head>
        <script type="application/ld+json">
        {"@type": "Recipe", "name": "Tomato Soup", "recipeIngredient": ["6 tomatoes"]}
        </script>
        </head><body></body></html>
        """
        recipes = extract_jsonld_recipes(html)
        assert len(recipes) == 1
        assert recipes[0]["name"] == "Tomato Soup"

    def test_recipe_in_graph(self) -> None:
        html = """
        <html><head>
        <script type="application/ld+json">
        {"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "name": "My Blog"},
            {"@type": "Recipe", "name": "Pasta"}
        ]}
        </script>
        </head><body></body></html>
        """
        recipes = extract_jsonld_recipes(html)
        assert len(recipes) == 1
        assert recipes[0]["name"] == "Pasta"

    def test_recipe_type_as_list(self) -> None:
        html = """
        <script type="application/ld+json">
        {"@type": ["Recipe", "HowTo"], "name": "Multi-type"}
        </script>
        """
        recipes = extract_jsonld_recipes(html)
        assert len(recipes) == 1

    def test_no_jsonld(self) -> None:
        html = "<html><body><h1>Not a recipe page</h1></body></html>"
        assert extract_jsonld_recipes(html) == []

    def test_invalid_json(self) -> None:
        html = '<script type="application/ld+json">{invalid json}</script>'
        assert extract_jsonld_recipes(html) == []

    def test_non_recipe_jsonld(self) -> None:
        html = """
        <script type="application/ld+json">
        {"@type": "Organization", "name": "Acme Corp"}
        </script>
        """
        assert extract_jsonld_recipes(html) == []

    def test_multiple_jsonld_blocks(self) -> None:
        html = """
        <script type="application/ld+json">
        {"@type": "Recipe", "name": "Recipe A"}
        </script>
        <script type="application/ld+json">
        {"@type": "Recipe", "name": "Recipe B"}
        </script>
        """
        recipes = extract_jsonld_recipes(html)
        assert len(recipes) == 2


# ---------------------------------------------------------------------------
# JSON-LD normalisation
# ---------------------------------------------------------------------------


class TestNormaliseJsonldRecipe:
    def test_full_recipe(self) -> None:
        ld = {
            "name": "Classic Risotto",
            "description": "Creamy Italian rice dish",
            "prepTime": "PT15M",
            "cookTime": "PT30M",
            "recipeYield": "4 servings",
            "recipeCuisine": "Italian",
            "recipeIngredient": ["300g arborio rice", "1L chicken stock", "1 onion"],
            "recipeInstructions": [
                {"@type": "HowToStep", "text": "Sauté onion in butter"},
                {"@type": "HowToStep", "text": "Add rice and toast for 2 minutes"},
                {"@type": "HowToStep", "text": "Gradually add stock, stirring"},
            ],
        }
        result = normalise_jsonld_recipe(ld)
        assert result["title"] == "Classic Risotto"
        assert result["description"] == "Creamy Italian rice dish"
        assert result["preparation_time_minutes"] == 15
        assert result["cooking_time_minutes"] == 30
        assert result["servings"] == 4
        assert result["cuisine_tags"] == ["Italian"]
        assert len(result["ingredients"]) == 3
        assert result["ingredients"][0]["ingredient_name"] == "300g arborio rice"
        assert len(result["instructions"]) == 3
        assert result["instructions"][0]["step_number"] == 1

    def test_total_time_only(self) -> None:
        ld = {
            "name": "Quick Dish",
            "totalTime": "PT40M",
            "recipeIngredient": ["salt"],
            "recipeInstructions": ["Cook it"],
        }
        result = normalise_jsonld_recipe(ld)
        assert result["preparation_time_minutes"] == 12  # 30% of 40
        assert result["cooking_time_minutes"] == 28  # 70% of 40

    def test_missing_fields(self) -> None:
        ld = {"name": "Minimal"}
        result = normalise_jsonld_recipe(ld)
        assert result["title"] == "Minimal"
        assert result["servings"] is None
        assert result["ingredients"] == []
        assert result["instructions"] == []

    def test_dietary_from_category(self) -> None:
        ld = {
            "name": "Veggie Bowl",
            "recipeCategory": ["Vegetarian", "Main Course"],
            "recipeIngredient": ["tofu"],
            "recipeInstructions": ["Mix"],
        }
        result = normalise_jsonld_recipe(ld)
        assert "vegetarian" in result["dietary_tags"]

    def test_instructions_as_howtosection(self) -> None:
        ld = {
            "name": "Sectioned Recipe",
            "recipeIngredient": ["flour"],
            "recipeInstructions": [
                {
                    "@type": "HowToSection",
                    "name": "Prep",
                    "itemListElement": [
                        {"@type": "HowToStep", "text": "Measure flour"},
                        {"@type": "HowToStep", "text": "Sift flour"},
                    ],
                },
                {"@type": "HowToStep", "text": "Mix everything"},
            ],
        }
        result = normalise_jsonld_recipe(ld)
        assert len(result["instructions"]) == 3
        assert result["instructions"][0]["step_number"] == 1
        assert result["instructions"][2]["step_number"] == 3


# ---------------------------------------------------------------------------
# ISO duration parsing
# ---------------------------------------------------------------------------


class TestParseIsoDuration:
    def test_minutes(self) -> None:
        assert _parse_iso_duration("PT30M") == 30

    def test_hours_minutes(self) -> None:
        assert _parse_iso_duration("PT1H15M") == 75

    def test_hours_only(self) -> None:
        assert _parse_iso_duration("PT2H") == 120

    def test_days(self) -> None:
        assert _parse_iso_duration("P1DT2H") == 1560  # 24*60 + 120

    def test_none(self) -> None:
        assert _parse_iso_duration(None) is None

    def test_empty(self) -> None:
        assert _parse_iso_duration("") is None

    def test_seconds_rounds_up(self) -> None:
        assert _parse_iso_duration("PT5M45S") == 6  # 45s >= 30 → round up


# ---------------------------------------------------------------------------
# Yield parsing
# ---------------------------------------------------------------------------


class TestParseYield:
    def test_integer(self) -> None:
        assert _parse_yield(4) == 4

    def test_string_with_number(self) -> None:
        assert _parse_yield("6 servings") == 6

    def test_list(self) -> None:
        assert _parse_yield(["8"]) == 8

    def test_none(self) -> None:
        assert _parse_yield(None) is None

    def test_string_no_number(self) -> None:
        assert _parse_yield("a few") is None


# ---------------------------------------------------------------------------
# HTML stripping
# ---------------------------------------------------------------------------


class TestHtmlToText:
    def test_strips_tags(self) -> None:
        html = "<html><body><h1>Title</h1><p>Hello world</p></body></html>"
        text = html_to_text(html)
        assert "Title" in text
        assert "Hello world" in text
        assert "<h1>" not in text

    def test_skips_script_style(self) -> None:
        html = (
            "<body><script>var x = 1;</script><p>Visible</p><style>.a{}</style></body>"
        )
        text = html_to_text(html)
        assert "Visible" in text
        assert "var x" not in text
        assert ".a{}" not in text

    def test_truncation(self) -> None:
        html = "<p>" + "a" * 20_000 + "</p>"
        text = html_to_text(html, max_length=100)
        assert len(text) < 200
        assert "[…truncated]" in text


# ---------------------------------------------------------------------------
# Instruction parsing
# ---------------------------------------------------------------------------


class TestParseInstructions:
    def test_string(self) -> None:
        result = _parse_instructions("Cook everything together.")
        assert len(result) == 1
        assert result[0]["step_number"] == 1

    def test_list_of_strings(self) -> None:
        result = _parse_instructions(["Step one", "Step two"])
        assert len(result) == 2
        assert result[1]["step_number"] == 2

    def test_list_of_howtostep(self) -> None:
        result = _parse_instructions(
            [
                {"@type": "HowToStep", "text": "Preheat oven"},
                {"@type": "HowToStep", "text": "Mix ingredients"},
            ]
        )
        assert len(result) == 2
        assert result[0]["instruction_text"] == "Preheat oven"
