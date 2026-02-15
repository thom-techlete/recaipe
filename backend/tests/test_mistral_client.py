import pytest

from app.core.mistral_client import MistralRecipeExtractorClient


def test_mistral_client_init() -> None:
    client = MistralRecipeExtractorClient(api_key="test-key", model="mistral-medium")
    assert client.api_key == "test-key"
    assert client.model == "mistral-medium"


@pytest.mark.anyio
async def test_extract_from_text_not_implemented() -> None:
    client = MistralRecipeExtractorClient(api_key="test-key")
    with pytest.raises(NotImplementedError, match="Phase 2"):
        await client.extract_from_text("some recipe text")


@pytest.mark.anyio
async def test_extract_from_html_not_implemented() -> None:
    client = MistralRecipeExtractorClient(api_key="test-key")
    with pytest.raises(NotImplementedError, match="Phase 3"):
        await client.extract_from_html("<html></html>", "http://example.com")


@pytest.mark.anyio
async def test_extract_from_image_not_implemented() -> None:
    client = MistralRecipeExtractorClient(api_key="test-key")
    with pytest.raises(NotImplementedError, match="Phase 5"):
        await client.extract_from_image("base64data")


@pytest.mark.anyio
async def test_normalize_ingredient_not_implemented() -> None:
    client = MistralRecipeExtractorClient(api_key="test-key")
    with pytest.raises(NotImplementedError, match="Phase 6"):
        await client.normalize_ingredient("2 cups flour")


@pytest.mark.anyio
async def test_generate_meal_plan_not_implemented() -> None:
    client = MistralRecipeExtractorClient(api_key="test-key")
    with pytest.raises(NotImplementedError, match="Phase 8"):
        await client.generate_meal_plan({}, [])
