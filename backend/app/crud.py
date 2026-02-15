import uuid
from typing import Any

from sqlmodel import Session, col, func, select

from app.core.security import get_password_hash, verify_password
from app.models import (
    ExtractionCache,
    Ingredient,
    Item,
    ItemCreate,
    Recipe,
    RecipeCreate,
    RecipeIngredient,
    RecipeInstruction,
    RecipeUpdate,
    User,
    UserCreate,
    UserUpdate,
)


def create_user(*, session: Session, user_create: UserCreate) -> User:
    db_obj = User.model_validate(
        user_create, update={"hashed_password": get_password_hash(user_create.password)}
    )
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def update_user(*, session: Session, db_user: User, user_in: UserUpdate) -> Any:
    user_data = user_in.model_dump(exclude_unset=True)
    extra_data = {}
    if "password" in user_data:
        password = user_data["password"]
        hashed_password = get_password_hash(password)
        extra_data["hashed_password"] = hashed_password
    db_user.sqlmodel_update(user_data, update=extra_data)
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user


def get_user_by_email(*, session: Session, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    session_user = session.exec(statement).first()
    return session_user


# Dummy hash to use for timing attack prevention when user is not found
# This is an Argon2 hash of a random password, used to ensure constant-time comparison
DUMMY_HASH = "$argon2id$v=19$m=65536,t=3,p=4$MjQyZWE1MzBjYjJlZTI0Yw$YTU4NGM5ZTZmYjE2NzZlZjY0ZWY3ZGRkY2U2OWFjNjk"


def authenticate(*, session: Session, email: str, password: str) -> User | None:
    db_user = get_user_by_email(session=session, email=email)
    if not db_user:
        # Prevent timing attacks by running password verification even when user doesn't exist
        # This ensures the response time is similar whether or not the email exists
        verify_password(password, DUMMY_HASH)
        return None
    verified, updated_password_hash = verify_password(password, db_user.hashed_password)
    if not verified:
        return None
    if updated_password_hash:
        db_user.hashed_password = updated_password_hash
        session.add(db_user)
        session.commit()
        session.refresh(db_user)
    return db_user


def create_item(*, session: Session, item_in: ItemCreate, owner_id: uuid.UUID) -> Item:
    db_item = Item.model_validate(item_in, update={"owner_id": owner_id})
    session.add(db_item)
    session.commit()
    session.refresh(db_item)
    return db_item


# ---------------------------------------------------------------------------
# Ingredient helpers
# ---------------------------------------------------------------------------


def get_or_create_ingredient(*, session: Session, name: str) -> Ingredient:
    """Return existing ingredient by name (case-insensitive) or create a new one."""
    normalized = name.strip().lower()
    statement = select(Ingredient).where(Ingredient.name == normalized)
    ingredient = session.exec(statement).first()
    if ingredient:
        return ingredient
    ingredient = Ingredient(name=normalized)
    session.add(ingredient)
    session.commit()
    session.refresh(ingredient)
    return ingredient


# ---------------------------------------------------------------------------
# Recipe CRUD
# ---------------------------------------------------------------------------


def create_recipe(
    *, session: Session, recipe_in: RecipeCreate, owner_id: uuid.UUID
) -> Recipe:
    """Create a recipe with optional nested ingredients and instructions."""
    # Extract nested data before validating the flat recipe fields
    ingredients_data = recipe_in.ingredients or []
    instructions_data = recipe_in.instructions or []

    recipe_dict = recipe_in.model_dump(exclude={"ingredients", "instructions"})
    recipe = Recipe(**recipe_dict, owner_id=owner_id)
    session.add(recipe)
    session.flush()  # get recipe.id without committing

    # Create ingredients
    for idx, ing_data in enumerate(ingredients_data):
        ingredient = get_or_create_ingredient(
            session=session, name=ing_data.ingredient_name
        )
        recipe_ingredient = RecipeIngredient(
            recipe_id=recipe.id,
            ingredient_id=ingredient.id,
            quantity=ing_data.quantity,
            unit=ing_data.unit,
            notes=ing_data.notes,
            sequence_order=ing_data.sequence_order
            if ing_data.sequence_order is not None
            else idx + 1,
        )
        session.add(recipe_ingredient)

    # Create instructions
    for inst_data in instructions_data:
        instruction = RecipeInstruction(
            recipe_id=recipe.id,
            step_number=inst_data.step_number,
            instruction_text=inst_data.instruction_text,
            duration_minutes=inst_data.duration_minutes,
        )
        session.add(instruction)

    session.commit()
    session.refresh(recipe)
    return recipe


def get_recipe(*, session: Session, recipe_id: uuid.UUID) -> Recipe | None:
    """Get a single recipe by ID."""
    return session.get(Recipe, recipe_id)


def get_recipes_by_owner(
    *,
    session: Session,
    owner_id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
) -> tuple[list[Recipe], int]:
    """Return recipes owned by a user with count."""
    count_statement = (
        select(func.count()).select_from(Recipe).where(Recipe.owner_id == owner_id)
    )
    count = session.exec(count_statement).one()

    statement = (
        select(Recipe)
        .where(Recipe.owner_id == owner_id)
        .order_by(col(Recipe.created_at).desc())
        .offset(skip)
        .limit(limit)
    )
    recipes = list(session.exec(statement).all())
    return recipes, count


def update_recipe(
    *, session: Session, db_recipe: Recipe, recipe_in: RecipeUpdate
) -> Recipe:
    """Update recipe fields (partial update). Optionally replaces ingredients/instructions."""
    ingredients_data = recipe_in.ingredients
    instructions_data = recipe_in.instructions

    update_dict = recipe_in.model_dump(
        exclude_unset=True, exclude={"ingredients", "instructions"}
    )
    db_recipe.sqlmodel_update(update_dict)

    # Replace ingredients if provided
    if ingredients_data is not None:
        # Remove old recipe_ingredients
        for ri in list(db_recipe.ingredients):
            session.delete(ri)
        session.flush()
        for idx, ing_data in enumerate(ingredients_data):
            ingredient = get_or_create_ingredient(
                session=session, name=ing_data.ingredient_name
            )
            ri = RecipeIngredient(
                recipe_id=db_recipe.id,
                ingredient_id=ingredient.id,
                quantity=ing_data.quantity,
                unit=ing_data.unit,
                notes=ing_data.notes,
                sequence_order=ing_data.sequence_order
                if ing_data.sequence_order is not None
                else idx + 1,
            )
            session.add(ri)

    # Replace instructions if provided
    if instructions_data is not None:
        for inst in list(db_recipe.instructions):
            session.delete(inst)
        session.flush()
        for inst_data in instructions_data:
            inst = RecipeInstruction(
                recipe_id=db_recipe.id,
                step_number=inst_data.step_number,
                instruction_text=inst_data.instruction_text,
                duration_minutes=inst_data.duration_minutes,
            )
            session.add(inst)

    session.add(db_recipe)
    session.commit()
    session.refresh(db_recipe)
    return db_recipe


def delete_recipe(*, session: Session, db_recipe: Recipe) -> None:
    """Delete a recipe (cascade deletes ingredients & instructions)."""
    session.delete(db_recipe)
    session.commit()


def search_recipes(
    *,
    session: Session,
    query: str,
    owner_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 100,
) -> tuple[list[Recipe], int]:
    """Search recipes by title or description (case-insensitive ILIKE).

    When *owner_id* is provided, only that user's recipes are searched.
    """
    pattern = f"%{query}%"
    base = select(Recipe).where(
        (col(Recipe.title).ilike(pattern)) | (col(Recipe.description).ilike(pattern))
    )
    if owner_id is not None:
        base = base.where(Recipe.owner_id == owner_id)

    count_stmt = select(func.count()).select_from(base.subquery())
    count = session.exec(count_stmt).one()

    results_stmt = (
        base.order_by(col(Recipe.created_at).desc()).offset(skip).limit(limit)
    )
    recipes = list(session.exec(results_stmt).all())
    return recipes, count


# ---------------------------------------------------------------------------
# ExtractionCache CRUD
# ---------------------------------------------------------------------------


def get_extraction_cache(
    *, session: Session, source_hash: str, extraction_method: str
) -> ExtractionCache | None:
    """Look up a cached extraction by source hash and method."""
    statement = select(ExtractionCache).where(
        ExtractionCache.source_hash == source_hash,
        ExtractionCache.extraction_method == extraction_method,
    )
    return session.exec(statement).first()


def create_extraction_cache(
    *,
    session: Session,
    source_hash: str,
    extraction_method: str,
    extracted_data: dict,
    recipe_id: uuid.UUID | None = None,
) -> ExtractionCache:
    """Store extraction results in the cache."""
    cache_entry = ExtractionCache(
        source_hash=source_hash,
        extraction_method=extraction_method,
        extracted_data=extracted_data,
        recipe_id=recipe_id,
    )
    session.add(cache_entry)
    session.commit()
    session.refresh(cache_entry)
    return cache_entry
