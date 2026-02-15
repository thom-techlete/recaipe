"""URL-based recipe extraction service.

Flow:
1. Validate and fetch the URL.
2. Attempt JSON-LD structured-data extraction.
3. On failure, fall back to Mistral LLM extraction from stripped text.
4. Cache the result to avoid duplicate work.
"""

from __future__ import annotations

import logging
from urllib.parse import urlparse

import httpx
from sqlmodel import Session

from app import crud
from app.core.mistral_client import MistralRecipeExtractorClient
from app.services.html_parser import (
    extract_jsonld_recipes,
    html_to_text,
    normalise_jsonld_recipe,
)
from app.services.recipe_extraction import (
    ExtractionValidationError,
    RecipeExtractionService,
)

logger = logging.getLogger(__name__)

# Allowed URL schemes
_ALLOWED_SCHEMES = frozenset({"http", "https"})

# Domains we refuse to fetch (security)
_BLOCKED_HOSTS = frozenset({"localhost", "127.0.0.1", "0.0.0.0", "[::1]"})

# Request settings
_TIMEOUT = httpx.Timeout(connect=10.0, read=20.0, write=10.0, pool=10.0)
_MAX_RESPONSE_BYTES = 5 * 1024 * 1024  # 5 MB
_USER_AGENT = "RecAIPe/1.0 (recipe-extraction-bot)"


class URLFetchError(Exception):
    """Raised when the URL cannot be fetched."""


class URLValidationError(Exception):
    """Raised when the URL fails security / format validation."""


class URLExtractionService:
    """Orchestrates recipe extraction from a URL."""

    def __init__(self, mistral_client: MistralRecipeExtractorClient):
        self._mistral = mistral_client
        self._extraction_service = RecipeExtractionService(mistral_client)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def extract_from_url(
        self, *, session: Session, url: str, auto_save: bool = False
    ) -> dict:
        """Extract a recipe from a URL.

        Strategy:
        1. Check cache.
        2. Fetch and validate URL.
        3. Try JSON-LD structured data.
        4. Fall back to Mistral HTML extraction.
        5. Validate, normalise, and cache.

        Returns a dict compatible with ``RecipeCreate``.
        """
        self._validate_url(url)

        source_hash = RecipeExtractionService._hash_input(url)
        method = "url"

        # 1. Check cache
        cached = crud.get_extraction_cache(
            session=session,
            source_hash=source_hash,
            extraction_method=method,
        )
        if cached and cached.extracted_data:
            logger.info("Cache hit for URL extraction (url=%s)", url)
            return cached.extracted_data

        # 2. Fetch
        html = await self._fetch_url(url)

        # 3. Try JSON-LD
        extraction_source = "jsonld"
        recipes = extract_jsonld_recipes(html)
        if recipes:
            logger.info("Found %d JSON-LD recipe(s) on %s", len(recipes), url)
            raw = normalise_jsonld_recipe(recipes[0])
        else:
            # 4. Fallback to Mistral
            extraction_source = "mistral"
            logger.info("No JSON-LD found on %s, falling back to Mistral", url)
            stripped_text = html_to_text(html)
            if len(stripped_text.strip()) < 50:
                raise ExtractionValidationError(
                    "Page content too short — does this URL contain a recipe?"
                )
            raw = await self._mistral.extract_from_html(stripped_text, url)

        # 5. Validate & normalise
        self._extraction_service._validate_extraction(raw)
        result = self._extraction_service._normalise_to_recipe_create(
            raw, source_type="url"
        )
        result["source_url"] = url

        # 6. Cache
        crud.create_extraction_cache(
            session=session,
            source_hash=source_hash,
            extraction_method=method,
            extracted_data=result,
        )

        logger.info(
            "URL extraction complete (source=%s, title=%s)",
            extraction_source,
            result.get("title"),
        )
        return result

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_url(url: str) -> None:
        """Check the URL for basic validity and security."""
        parsed = urlparse(url)
        if parsed.scheme not in _ALLOWED_SCHEMES:
            raise URLValidationError(
                f"Invalid URL scheme '{parsed.scheme}' — only http/https allowed"
            )
        hostname = (parsed.hostname or "").lower()
        if not hostname:
            raise URLValidationError("URL has no hostname")
        if hostname in _BLOCKED_HOSTS:
            raise URLValidationError(
                f"Blocked host '{hostname}' — cannot fetch local addresses"
            )
        # Block private IP ranges (simple check)
        if hostname.startswith(("10.", "192.168.", "172.")):
            raise URLValidationError(
                f"Blocked host '{hostname}' — cannot fetch private network addresses"
            )

    @staticmethod
    async def _fetch_url(url: str) -> str:
        """Fetch URL content with timeouts and size limits."""
        try:
            async with httpx.AsyncClient(
                timeout=_TIMEOUT,
                follow_redirects=True,
                max_redirects=5,
                headers={"User-Agent": _USER_AGENT},
            ) as client:
                response = await client.get(url)
                response.raise_for_status()

                # Check content type
                content_type = response.headers.get("content-type", "")
                if (
                    "text/html" not in content_type
                    and "application/xhtml" not in content_type
                ):
                    raise URLFetchError(
                        f"Unexpected content type '{content_type}' — expected HTML"
                    )

                # Check size
                content_length = response.headers.get("content-length")
                if content_length and int(content_length) > _MAX_RESPONSE_BYTES:
                    raise URLFetchError(
                        f"Response too large ({content_length} bytes, max {_MAX_RESPONSE_BYTES})"
                    )

                return response.text

        except httpx.TimeoutException as exc:
            raise URLFetchError(f"Request timed out: {exc}") from exc
        except httpx.HTTPStatusError as exc:
            raise URLFetchError(
                f"HTTP {exc.response.status_code}: {exc.response.reason_phrase}"
            ) from exc
        except httpx.RequestError as exc:
            raise URLFetchError(f"Request failed: {exc}") from exc
