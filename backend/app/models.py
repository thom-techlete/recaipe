import uuid
from datetime import datetime, timezone

from pydantic import EmailStr
from sqlalchemy import Column, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, Relationship, SQLModel


def get_datetime_utc() -> datetime:
    return datetime.now(timezone.utc)


# Shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on update, all are optional
class UserUpdate(UserBase):
    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


# Database model, database table inferred from class name
class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    items: list["Item"] = Relationship(back_populates="owner", cascade_delete=True)
    recipes: list["Recipe"] = Relationship(back_populates="owner", cascade_delete=True)


# Properties to return via API, id is always required
class UserPublic(UserBase):
    id: uuid.UUID
    created_at: datetime | None = None


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


# Shared properties
class ItemBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Properties to receive on item creation
class ItemCreate(ItemBase):
    pass


# Properties to receive on item update
class ItemUpdate(ItemBase):
    title: str | None = Field(default=None, min_length=1, max_length=255)  # type: ignore


# Database model, database table inferred from class name
class Item(ItemBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


# Properties to return via API, id is always required
class ItemPublic(ItemBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime | None = None


class ItemsPublic(SQLModel):
    data: list[ItemPublic]
    count: int


# ---------------------------------------------------------------------------
# Recipe models
# ---------------------------------------------------------------------------


# Shared properties
class RecipeBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    source_url: str | None = Field(default=None, max_length=512)
    source_type: str | None = Field(
        default="manual", max_length=50
    )  # url, youtube, image_ocr, text, manual
    raw_content: str | None = None
    preparation_time_minutes: int | None = None
    cooking_time_minutes: int | None = None
    servings: int | None = None
    difficulty_level: str | None = Field(
        default=None, max_length=20
    )  # easy, medium, hard
    cuisine_tags: list[str] | None = Field(
        default=None, sa_column=Column(JSONB, nullable=True)
    )
    dietary_tags: list[str] | None = Field(
        default=None, sa_column=Column(JSONB, nullable=True)
    )
    user_notes: str | None = None
    is_public: bool = False
    favorite: bool = False


class RecipeCreate(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    source_url: str | None = Field(default=None, max_length=512)
    source_type: str | None = Field(default="manual", max_length=50)
    raw_content: str | None = None
    preparation_time_minutes: int | None = None
    cooking_time_minutes: int | None = None
    servings: int | None = None
    difficulty_level: str | None = Field(default=None, max_length=20)
    cuisine_tags: list[str] | None = None
    dietary_tags: list[str] | None = None
    user_notes: str | None = None
    is_public: bool = False
    favorite: bool = False
    # Nested creation helpers (not stored directly on Recipe table)
    ingredients: list["RecipeIngredientCreate"] | None = None
    instructions: list["RecipeInstructionCreate"] | None = None


class RecipeUpdate(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    source_url: str | None = Field(default=None, max_length=512)
    source_type: str | None = Field(default=None, max_length=50)
    raw_content: str | None = None
    preparation_time_minutes: int | None = None
    cooking_time_minutes: int | None = None
    servings: int | None = None
    difficulty_level: str | None = Field(default=None, max_length=20)
    cuisine_tags: list[str] | None = None
    dietary_tags: list[str] | None = None
    user_notes: str | None = None
    is_public: bool | None = None
    favorite: bool | None = None
    ingredients: list["RecipeIngredientCreate"] | None = None
    instructions: list["RecipeInstructionCreate"] | None = None


# Database model
class Recipe(RecipeBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    extraction_method: str | None = Field(default=None, max_length=50)
    extraction_date: datetime | None = Field(
        default=None,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    updated_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    # Relationships
    owner: User | None = Relationship(back_populates="recipes")
    ingredients: list["RecipeIngredient"] = Relationship(
        back_populates="recipe", cascade_delete=True
    )
    instructions: list["RecipeInstruction"] = Relationship(
        back_populates="recipe", cascade_delete=True
    )


class RecipePublic(SQLModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    description: str | None = None
    source_url: str | None = None
    source_type: str | None = None
    preparation_time_minutes: int | None = None
    cooking_time_minutes: int | None = None
    servings: int | None = None
    difficulty_level: str | None = None
    cuisine_tags: list[str] | None = None
    dietary_tags: list[str] | None = None
    user_notes: str | None = None
    is_public: bool = False
    favorite: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
    ingredients: list["RecipeIngredientPublic"] = []
    instructions: list["RecipeInstructionPublic"] = []


class RecipesPublic(SQLModel):
    data: list[RecipePublic]
    count: int


# ---------------------------------------------------------------------------
# Ingredient model
# ---------------------------------------------------------------------------


class IngredientBase(SQLModel):
    name: str = Field(max_length=255, unique=True, index=True)
    category: str | None = Field(default=None, max_length=50)
    calories_per_unit: float | None = None
    unit_type: str | None = Field(default=None, max_length=50)
    is_common: bool = False


class Ingredient(IngredientBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    recipe_ingredients: list["RecipeIngredient"] = Relationship(
        back_populates="ingredient"
    )


class IngredientPublic(IngredientBase):
    id: uuid.UUID


# ---------------------------------------------------------------------------
# RecipeIngredient (join table with extra fields)
# ---------------------------------------------------------------------------


class RecipeIngredientCreate(SQLModel):
    ingredient_name: str = Field(max_length=255)
    quantity: float | None = None
    unit: str | None = Field(default=None, max_length=50)
    notes: str | None = Field(default=None, max_length=255)
    sequence_order: int | None = None


class RecipeIngredient(SQLModel, table=True):
    __tablename__ = "recipe_ingredient"  # type: ignore
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    recipe_id: uuid.UUID = Field(
        foreign_key="recipe.id", nullable=False, ondelete="CASCADE"
    )
    ingredient_id: uuid.UUID = Field(foreign_key="ingredient.id", nullable=False)
    quantity: float | None = None
    unit: str | None = Field(default=None, max_length=50)
    notes: str | None = Field(default=None, max_length=255)
    sequence_order: int | None = None
    # Relationships
    recipe: Recipe | None = Relationship(back_populates="ingredients")
    ingredient: Ingredient | None = Relationship(back_populates="recipe_ingredients")


class RecipeIngredientPublic(SQLModel):
    id: uuid.UUID
    ingredient_id: uuid.UUID
    ingredient_name: str | None = None
    quantity: float | None = None
    unit: str | None = None
    notes: str | None = None
    sequence_order: int | None = None


# ---------------------------------------------------------------------------
# RecipeInstruction
# ---------------------------------------------------------------------------


class RecipeInstructionCreate(SQLModel):
    step_number: int
    instruction_text: str
    duration_minutes: int | None = None


class RecipeInstruction(SQLModel, table=True):
    __tablename__ = "recipe_instruction"  # type: ignore
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    recipe_id: uuid.UUID = Field(
        foreign_key="recipe.id", nullable=False, ondelete="CASCADE"
    )
    step_number: int
    instruction_text: str
    duration_minutes: int | None = None
    # Relationship
    recipe: Recipe | None = Relationship(back_populates="instructions")


class RecipeInstructionPublic(SQLModel):
    id: uuid.UUID
    step_number: int
    instruction_text: str
    duration_minutes: int | None = None


# ---------------------------------------------------------------------------
# ExtractionCache model
# ---------------------------------------------------------------------------


class ExtractionCacheBase(SQLModel):
    source_hash: str = Field(max_length=64, index=True)
    extraction_method: str = Field(max_length=50)
    extracted_data: dict | None = Field(
        default=None, sa_column=Column(JSONB, nullable=True)
    )


class ExtractionCache(ExtractionCacheBase, table=True):
    __tablename__ = "extraction_cache"  # type: ignore
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    recipe_id: uuid.UUID | None = Field(default=None, foreign_key="recipe.id")
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    expires_at: datetime | None = Field(
        default=None,
        sa_type=DateTime(timezone=True),  # type: ignore
    )


class ExtractionCachePublic(SQLModel):
    id: uuid.UUID
    source_hash: str
    extraction_method: str
    extracted_data: dict | None = None
    recipe_id: uuid.UUID | None = None
    created_at: datetime | None = None


# ---------------------------------------------------------------------------
# Text extraction request / response
# ---------------------------------------------------------------------------


class TextExtractionRequest(SQLModel):
    """Body for POST /recipes/parse/text."""

    text: str = Field(min_length=10, max_length=50_000)
    auto_save: bool = False  # when True, create the recipe immediately


class TextExtractionResponse(SQLModel):
    """Response for POST /recipes/parse/text."""

    extracted: dict
    recipe: RecipePublic | None = None  # populated when auto_save=True


# ---------------------------------------------------------------------------
# URL extraction request / response
# ---------------------------------------------------------------------------


class URLExtractionRequest(SQLModel):
    """Body for POST /recipes/parse/url."""

    url: str = Field(min_length=10, max_length=2048)
    auto_save: bool = False


class URLExtractionResponse(SQLModel):
    """Response for POST /recipes/parse/url."""

    extracted: dict
    source_url: str
    extraction_method: str  # "jsonld" or "mistral"
    recipe: RecipePublic | None = None


# Generic message
class Message(SQLModel):
    message: str


# JSON payload containing access token
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


# Contents of JWT token
class TokenPayload(SQLModel):
    sub: str | None = None


class NewPassword(SQLModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)
