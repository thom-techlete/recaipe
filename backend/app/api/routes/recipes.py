import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import col, func, select

from app import crud
from app.api.deps import CurrentUser, SessionDep
from app.core.config import settings
from app.core.mistral_client import MistralRecipeExtractorClient
from app.models import (
    Message,
    Recipe,
    RecipeCreate,
    RecipeIngredientPublic,
    RecipeInstructionPublic,
    RecipePublic,
    RecipesPublic,
    RecipeUpdate,
    TextExtractionRequest,
    TextExtractionResponse,
    URLExtractionRequest,
    URLExtractionResponse,
)
from app.services import (
    ExtractionValidationError,
    RecipeExtractionService,
    URLExtractionService,
    URLFetchError,
    URLValidationError,
)

router = APIRouter(prefix="/recipes", tags=["recipes"])


def _recipe_to_public(recipe: Recipe) -> RecipePublic:
    """Convert a Recipe ORM instance to RecipePublic, resolving nested data."""
    ingredients_public = [
        RecipeIngredientPublic(
            id=ri.id,
            ingredient_id=ri.ingredient_id,
            ingredient_name=ri.ingredient.name if ri.ingredient else None,
            quantity=ri.quantity,
            unit=ri.unit,
            notes=ri.notes,
            sequence_order=ri.sequence_order,
        )
        for ri in sorted(recipe.ingredients, key=lambda x: x.sequence_order or 0)
    ]
    instructions_public = [
        RecipeInstructionPublic(
            id=inst.id,
            step_number=inst.step_number,
            instruction_text=inst.instruction_text,
            duration_minutes=inst.duration_minutes,
        )
        for inst in sorted(recipe.instructions, key=lambda x: x.step_number)
    ]
    return RecipePublic(
        id=recipe.id,
        owner_id=recipe.owner_id,
        title=recipe.title,
        description=recipe.description,
        source_url=recipe.source_url,
        source_type=recipe.source_type,
        preparation_time_minutes=recipe.preparation_time_minutes,
        cooking_time_minutes=recipe.cooking_time_minutes,
        servings=recipe.servings,
        difficulty_level=recipe.difficulty_level,
        cuisine_tags=recipe.cuisine_tags,
        dietary_tags=recipe.dietary_tags,
        user_notes=recipe.user_notes,
        is_public=recipe.is_public,
        favorite=recipe.favorite,
        created_at=recipe.created_at,
        updated_at=recipe.updated_at,
        ingredients=ingredients_public,
        instructions=instructions_public,
    )


@router.get("/", response_model=RecipesPublic)
def read_recipes(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """Retrieve recipes for the current user (superusers see all)."""
    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(Recipe)
        count = session.exec(count_statement).one()
        statement = (
            select(Recipe)
            .order_by(col(Recipe.created_at).desc())
            .offset(skip)
            .limit(limit)
        )
        recipes = session.exec(statement).all()
    else:
        recipes, count = crud.get_recipes_by_owner(
            session=session, owner_id=current_user.id, skip=skip, limit=limit
        )
    return RecipesPublic(data=[_recipe_to_public(r) for r in recipes], count=count)


@router.get("/search", response_model=RecipesPublic)
def search_recipes(
    session: SessionDep,
    current_user: CurrentUser,
    q: str = "",
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """Search recipes by title or description."""
    if not q:
        return RecipesPublic(data=[], count=0)
    owner_id = None if current_user.is_superuser else current_user.id
    recipes, count = crud.search_recipes(
        session=session, query=q, owner_id=owner_id, skip=skip, limit=limit
    )
    return RecipesPublic(data=[_recipe_to_public(r) for r in recipes], count=count)


@router.post("/parse/text", response_model=TextExtractionResponse)
async def parse_text(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    body: TextExtractionRequest,
) -> Any:
    """Extract structured recipe data from plain text using Mistral.

    When ``auto_save`` is ``True`` the extracted recipe is persisted
    immediately and returned alongside the raw extraction result.
    """
    mistral_client = MistralRecipeExtractorClient(
        api_key=settings.MISTRAL_API_KEY,
        model=settings.MISTRAL_MODEL,
    )
    service = RecipeExtractionService(mistral_client)

    try:
        extracted = await service.extract_from_text(session=session, text=body.text)
    except ExtractionValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Extraction failed: {exc}",
        )

    recipe_public: RecipePublic | None = None
    if body.auto_save:
        recipe_in = RecipeCreate(**extracted)
        recipe = crud.create_recipe(
            session=session, recipe_in=recipe_in, owner_id=current_user.id
        )
        recipe_public = _recipe_to_public(recipe)

    return TextExtractionResponse(extracted=extracted, recipe=recipe_public)


@router.post("/parse/url", response_model=URLExtractionResponse)
async def parse_url(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    body: URLExtractionRequest,
) -> Any:
    """Extract a recipe from a URL.

    Tries schema.org JSON-LD structured data first, then falls back to
    Mistral-based extraction from the page's visible text content.

    When ``auto_save`` is ``True`` the extracted recipe is persisted
    immediately and returned alongside the raw extraction result.
    """
    mistral_client = MistralRecipeExtractorClient(
        api_key=settings.MISTRAL_API_KEY,
        model=settings.MISTRAL_MODEL,
    )
    service = URLExtractionService(mistral_client)

    try:
        extracted = await service.extract_from_url(session=session, url=body.url)
    except URLValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except URLFetchError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except ExtractionValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"URL extraction failed: {exc}",
        )

    # Determine extraction method for the response
    extraction_method = "jsonld" if extracted.get("source_url") else "mistral"
    # source_url is always set by the service
    source_url = extracted.get("source_url", body.url)

    recipe_public: RecipePublic | None = None
    if body.auto_save:
        recipe_in = RecipeCreate(**extracted)
        recipe = crud.create_recipe(
            session=session, recipe_in=recipe_in, owner_id=current_user.id
        )
        recipe_public = _recipe_to_public(recipe)

    return URLExtractionResponse(
        extracted=extracted,
        source_url=source_url,
        extraction_method=extraction_method,
        recipe=recipe_public,
    )


@router.get("/{id}", response_model=RecipePublic)
def read_recipe(session: SessionDep, current_user: CurrentUser, id: uuid.UUID) -> Any:
    """Get recipe by ID."""
    recipe = crud.get_recipe(session=session, recipe_id=id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if not current_user.is_superuser and recipe.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return _recipe_to_public(recipe)


@router.post("/", response_model=RecipePublic)
def create_recipe(
    *, session: SessionDep, current_user: CurrentUser, recipe_in: RecipeCreate
) -> Any:
    """Create new recipe."""
    recipe = crud.create_recipe(
        session=session, recipe_in=recipe_in, owner_id=current_user.id
    )
    return _recipe_to_public(recipe)


@router.put("/{id}", response_model=RecipePublic)
def update_recipe(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    recipe_in: RecipeUpdate,
) -> Any:
    """Update a recipe."""
    recipe = crud.get_recipe(session=session, recipe_id=id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if not current_user.is_superuser and recipe.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    updated = crud.update_recipe(session=session, db_recipe=recipe, recipe_in=recipe_in)
    return _recipe_to_public(updated)


@router.delete("/{id}")
def delete_recipe(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    """Delete a recipe."""
    recipe = crud.get_recipe(session=session, recipe_id=id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if not current_user.is_superuser and recipe.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    crud.delete_recipe(session=session, db_recipe=recipe)
    return Message(message="Recipe deleted successfully")
