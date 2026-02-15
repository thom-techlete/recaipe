import uuid

from sqlmodel import Session

from app import crud
from app.models import (
    Ingredient,
    Recipe,
    RecipeCreate,
    RecipeIngredientCreate,
    RecipeInstructionCreate,
    RecipeUpdate,
)
from tests.utils.recipe import create_random_recipe
from tests.utils.user import create_random_user
from tests.utils.utils import random_lower_string


def test_create_recipe(db: Session) -> None:
    title = random_lower_string()
    description = random_lower_string()
    recipe_in = RecipeCreate(title=title, description=description)
    user = create_random_user(db)
    recipe = crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=user.id)
    assert recipe.title == title
    assert recipe.description == description
    assert recipe.owner_id == user.id
    assert recipe.id is not None
    assert recipe.created_at is not None


def test_create_recipe_with_ingredients(db: Session) -> None:
    user = create_random_user(db)
    ingredients = [
        RecipeIngredientCreate(
            ingredient_name="olive oil", quantity=2.0, unit="tbsp", sequence_order=1
        ),
        RecipeIngredientCreate(
            ingredient_name="garlic", quantity=3.0, unit="cloves", sequence_order=2
        ),
    ]
    recipe_in = RecipeCreate(
        title="Pasta Aglio e Olio",
        description="Simple pasta dish",
        servings=4,
        cooking_time_minutes=20,
        ingredients=ingredients,
    )
    recipe = crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=user.id)
    assert recipe.title == "Pasta Aglio e Olio"
    assert len(recipe.ingredients) == 2
    # Verify ingredients were created in the ingredient table
    assert recipe.ingredients[0].ingredient is not None
    assert recipe.ingredients[0].ingredient.name == "olive oil"


def test_create_recipe_with_instructions(db: Session) -> None:
    user = create_random_user(db)
    instructions = [
        RecipeInstructionCreate(
            step_number=1, instruction_text="Boil water", duration_minutes=10
        ),
        RecipeInstructionCreate(
            step_number=2, instruction_text="Cook pasta", duration_minutes=8
        ),
    ]
    recipe_in = RecipeCreate(
        title="Simple Pasta",
        instructions=instructions,
    )
    recipe = crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=user.id)
    assert len(recipe.instructions) == 2
    assert recipe.instructions[0].step_number == 1
    assert recipe.instructions[0].instruction_text == "Boil water"


def test_get_recipe(db: Session) -> None:
    recipe = create_random_recipe(db)
    stored_recipe = crud.get_recipe(session=db, recipe_id=recipe.id)
    assert stored_recipe is not None
    assert stored_recipe.id == recipe.id
    assert stored_recipe.title == recipe.title
    assert stored_recipe.owner_id == recipe.owner_id


def test_get_recipe_not_found(db: Session) -> None:
    stored_recipe = crud.get_recipe(session=db, recipe_id=uuid.uuid4())
    assert stored_recipe is None


def test_get_recipes_by_owner(db: Session) -> None:
    user = create_random_user(db)
    for i in range(3):
        recipe_in = RecipeCreate(title=f"Recipe {i}")
        crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=user.id)

    recipes, count = crud.get_recipes_by_owner(
        session=db, owner_id=user.id, skip=0, limit=100
    )
    assert count >= 3
    assert all(r.owner_id == user.id for r in recipes)


def test_get_recipes_by_owner_pagination(db: Session) -> None:
    user = create_random_user(db)
    for i in range(5):
        recipe_in = RecipeCreate(title=f"Paginated Recipe {i}")
        crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=user.id)

    recipes, count = crud.get_recipes_by_owner(
        session=db, owner_id=user.id, skip=0, limit=2
    )
    assert len(recipes) == 2
    assert count >= 5


def test_update_recipe(db: Session) -> None:
    recipe = create_random_recipe(db)
    new_title = random_lower_string()
    recipe_update = RecipeUpdate(title=new_title, servings=6)
    updated = crud.update_recipe(
        session=db, db_recipe=recipe, recipe_in=recipe_update
    )
    assert updated.title == new_title
    assert updated.servings == 6
    assert updated.id == recipe.id


def test_update_recipe_partial(db: Session) -> None:
    recipe = create_random_recipe(db)
    original_title = recipe.title
    recipe_update = RecipeUpdate(favorite=True)
    updated = crud.update_recipe(
        session=db, db_recipe=recipe, recipe_in=recipe_update
    )
    assert updated.title == original_title
    assert updated.favorite is True


def test_delete_recipe(db: Session) -> None:
    recipe = create_random_recipe(db)
    recipe_id = recipe.id
    crud.delete_recipe(session=db, db_recipe=recipe)
    deleted = crud.get_recipe(session=db, recipe_id=recipe_id)
    assert deleted is None


def test_get_or_create_ingredient_creates(db: Session) -> None:
    unique_name = f"ingredient_{random_lower_string()}"
    ingredient = crud.get_or_create_ingredient(session=db, name=unique_name)
    assert ingredient.id is not None
    assert ingredient.name == unique_name


def test_get_or_create_ingredient_returns_existing(db: Session) -> None:
    unique_name = f"ingredient_{random_lower_string()}"
    first = crud.get_or_create_ingredient(session=db, name=unique_name)
    second = crud.get_or_create_ingredient(session=db, name=unique_name)
    assert first.id == second.id
