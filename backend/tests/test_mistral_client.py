from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.mistral_client import MistralRecipeExtractorClient


def test_mistral_client_init() -> None:
    client = MistralRecipeExtractorClient(api_key="test-key", model="mistral-medium")
    assert client.api_key == "test-key"
    assert client.model == "mistral-medium"


@pytest.mark.anyio
async def test_extract_from_text_calls_mistral() -> None:
    """extract_from_text should call the Mistral chat API with response_format."""
    client = MistralRecipeExtractorClient(api_key="test-key")

    mock_response = MagicMock()
    mock_response.choices = [
        MagicMock(
            message=MagicMock(
                content='{"title": "Test", "ingredients": [], "instructions": []}'
            )
        )
    ]
    mock_mistral = MagicMock()
    mock_mistral.chat.complete_async = AsyncMock(return_value=mock_response)
    client._client = mock_mistral  # inject mock so _get_client is not called

    result = await client.extract_from_text("Make a sandwich")
    assert result["title"] == "Test"

    # Verify response_format was passed
    call_kwargs = mock_mistral.chat.complete_async.call_args.kwargs
    assert "response_format" in call_kwargs
    assert call_kwargs["response_format"]["type"] == "json_schema"
    mock_mistral.chat.complete_async.assert_awaited_once()


@pytest.mark.anyio
async def test_extract_from_html_calls_mistral() -> None:
    """extract_from_html should call Mistral with response_format and URL context."""
    client = MistralRecipeExtractorClient(api_key="test-key")

    mock_response = MagicMock()
    mock_response.choices = [
        MagicMock(
            message=MagicMock(
                content='{"title": "Web Recipe", "ingredients": [], "instructions": []}'
            )
        )
    ]
    mock_mistral = MagicMock()
    mock_mistral.chat.complete_async = AsyncMock(return_value=mock_response)
    client._client = mock_mistral

    result = await client.extract_from_html(
        "Some page text", "https://example.com/recipe"
    )
    assert result["title"] == "Web Recipe"

    call_kwargs = mock_mistral.chat.complete_async.call_args.kwargs
    assert "response_format" in call_kwargs
    assert call_kwargs["response_format"]["type"] == "json_schema"
    # Verify URL is in the prompt
    prompt = mock_mistral.chat.complete_async.call_args.kwargs["messages"][0]["content"]
    assert "https://example.com/recipe" in prompt
    mock_mistral.chat.complete_async.assert_awaited_once()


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
