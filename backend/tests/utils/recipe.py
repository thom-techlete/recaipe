from sqlmodel import Session

from app import crud
from app.models import Recipe, RecipeCreate
from tests.utils.user import create_random_user
from tests.utils.utils import random_lower_string


def create_random_recipe(db: Session) -> Recipe:
    user = create_random_user(db)
    owner_id = user.id
    assert owner_id is not None
    title = random_lower_string()
    description = random_lower_string()
    recipe_in = RecipeCreate(title=title, description=description)
    return crud.create_recipe(session=db, recipe_in=recipe_in, owner_id=owner_id)
