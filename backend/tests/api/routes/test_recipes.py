import uuid

from fastapi.testclient import TestClient
from sqlmodel import Session

from app import crud
from app.core.config import settings
from app.models import RecipeCreate
from tests.utils.user import create_random_user


def test_create_recipe(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    data = {"title": "Test Recipe", "description": "A test recipe", "servings": 4}
    r = client.post(
        f"{settings.API_V1_STR}/recipes/",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    content = r.json()
    assert content["title"] == data["title"]
    assert content["description"] == data["description"]
    assert content["servings"] == data["servings"]
    assert "id" in content
    assert "owner_id" in content


def test_create_recipe_with_ingredients_and_instructions(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    data = {
        "title": "Pasta Carbonara",
        "description": "Classic Italian pasta dish",
        "servings": 2,
        "cooking_time_minutes": 25,
        "cuisine_tags": ["italian"],
        "dietary_tags": [],
        "ingredients": [
            {
                "ingredient_name": "spaghetti",
                "quantity": 200,
                "unit": "g",
                "sequence_order": 1,
            },
            {
                "ingredient_name": "eggs",
                "quantity": 3,
                "unit": "pieces",
                "sequence_order": 2,
            },
        ],
        "instructions": [
            {"step_number": 1, "instruction_text": "Boil pasta"},
            {"step_number": 2, "instruction_text": "Mix eggs and cheese"},
        ],
    }
    r = client.post(
        f"{settings.API_V1_STR}/recipes/",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    content = r.json()
    assert content["title"] == "Pasta Carbonara"
    assert len(content["ingredients"]) == 2
    assert len(content["instructions"]) == 2
    assert content["ingredients"][0]["ingredient_name"] == "spaghetti"


def test_read_recipe(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    user = create_random_user(db)
    recipe_in = RecipeCreate(title="Readable Recipe", description="desc")
    recipe = crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=user.id)
    r = client.get(
        f"{settings.API_V1_STR}/recipes/{recipe.id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    content = r.json()
    assert content["title"] == "Readable Recipe"
    assert content["id"] == str(recipe.id)


def test_read_recipe_not_found(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.get(
        f"{settings.API_V1_STR}/recipes/{uuid.uuid4()}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 404


def test_read_recipe_not_enough_permissions(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    other_user = create_random_user(db)
    recipe_in = RecipeCreate(title="Other User Recipe")
    recipe = crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=other_user.id)
    r = client.get(
        f"{settings.API_V1_STR}/recipes/{recipe.id}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403


def test_read_recipes(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    # Create a recipe via API first
    client.post(
        f"{settings.API_V1_STR}/recipes/",
        headers=superuser_token_headers,
        json={"title": "List Recipe 1"},
    )
    r = client.get(
        f"{settings.API_V1_STR}/recipes/",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    content = r.json()
    assert "data" in content
    assert "count" in content
    assert content["count"] >= 1


def test_update_recipe(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    user = create_random_user(db)
    recipe_in = RecipeCreate(title="Updatable Recipe")
    recipe = crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=user.id)
    r = client.put(
        f"{settings.API_V1_STR}/recipes/{recipe.id}",
        headers=superuser_token_headers,
        json={"title": "Updated Recipe", "servings": 8},
    )
    assert r.status_code == 200
    content = r.json()
    assert content["title"] == "Updated Recipe"
    assert content["servings"] == 8


def test_update_recipe_not_found(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.put(
        f"{settings.API_V1_STR}/recipes/{uuid.uuid4()}",
        headers=superuser_token_headers,
        json={"title": "Nope"},
    )
    assert r.status_code == 404


def test_update_recipe_not_enough_permissions(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    other_user = create_random_user(db)
    recipe_in = RecipeCreate(title="Not My Recipe")
    recipe = crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=other_user.id)
    r = client.put(
        f"{settings.API_V1_STR}/recipes/{recipe.id}",
        headers=normal_user_token_headers,
        json={"title": "Hijacked"},
    )
    assert r.status_code == 403


def test_delete_recipe(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    user = create_random_user(db)
    recipe_in = RecipeCreate(title="Deletable Recipe")
    recipe = crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=user.id)
    r = client.delete(
        f"{settings.API_V1_STR}/recipes/{recipe.id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    content = r.json()
    assert content["message"] == "Recipe deleted successfully"

    # Verify it's really gone
    r2 = client.get(
        f"{settings.API_V1_STR}/recipes/{recipe.id}",
        headers=superuser_token_headers,
    )
    assert r2.status_code == 404


def test_delete_recipe_not_found(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.delete(
        f"{settings.API_V1_STR}/recipes/{uuid.uuid4()}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 404


def test_delete_recipe_not_enough_permissions(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    other_user = create_random_user(db)
    recipe_in = RecipeCreate(title="Cannot Delete")
    recipe = crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=other_user.id)
    r = client.delete(
        f"{settings.API_V1_STR}/recipes/{recipe.id}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403


# ---------------------------------------------------------------------------
# Search endpoint tests
# ---------------------------------------------------------------------------


def test_search_recipes_by_title(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    # Create a recipe with a unique word in the title
    client.post(
        f"{settings.API_V1_STR}/recipes/",
        headers=superuser_token_headers,
        json={"title": "Delicious Tiramisu", "description": "Italian dessert"},
    )
    r = client.get(
        f"{settings.API_V1_STR}/recipes/search",
        headers=superuser_token_headers,
        params={"q": "Tiramisu"},
    )
    assert r.status_code == 200
    content = r.json()
    assert content["count"] >= 1
    titles = [item["title"] for item in content["data"]]
    assert any("Tiramisu" in t for t in titles)


def test_search_recipes_by_description(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    client.post(
        f"{settings.API_V1_STR}/recipes/",
        headers=superuser_token_headers,
        json={
            "title": "Mystery Cake",
            "description": "A unique flambe chocolate experience",
        },
    )
    r = client.get(
        f"{settings.API_V1_STR}/recipes/search",
        headers=superuser_token_headers,
        params={"q": "flambe"},
    )
    assert r.status_code == 200
    content = r.json()
    assert content["count"] >= 1


def test_search_recipes_no_results(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.get(
        f"{settings.API_V1_STR}/recipes/search",
        headers=superuser_token_headers,
        params={"q": "xyznonsensicalsearchterm999"},
    )
    assert r.status_code == 200
    content = r.json()
    assert content["count"] == 0
    assert content["data"] == []


def test_search_recipes_empty_query(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.get(
        f"{settings.API_V1_STR}/recipes/search",
        headers=superuser_token_headers,
        params={"q": ""},
    )
    assert r.status_code == 200
