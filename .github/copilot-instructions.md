# Copilot / AI Agent Instructions for RecAIPe

Purpose: give an AI coding agent the minimal, repository-specific knowledge needed to be productive immediately in this recipe management platform with AI-powered extraction and meal planning.

## 1. Read these docs first (single source of truth)
- `docs/ROADMAP.md` — implementation phases, API surface, progress tracking (start here)
- `docs/ARCHITECTURE.md` — high-level architecture, service boundaries, dataflow
- `docs/MISTRAL_INTEGRATION.md` — LLM/OCR prompts, client patterns, structured outputs

## 2. Big-picture architecture (what you must keep in mind)

### Backend: FastAPI + SQLModel + PostgreSQL
- Entry point: `backend/app/main.py`
- Models: `backend/app/models.py` — all SQLModel classes with UUID PKs (`uuid.uuid4()`)
- CRUD layer: `backend/app/crud.py` — database operations (create/read/update/delete)
- Services: `backend/app/services/` — business logic layer (e.g., `recipe_extraction.py`)
- Routes: `backend/app/api/routes/` — FastAPI route handlers
- Migrations: `backend/app/alembic/versions/*.py` — Alembic revisions for schema changes

**Key Pattern**: SQLModel combines ORM + Pydantic validation → define once, use everywhere:
```python
class Recipe(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(foreign_key="user.id", ondelete="CASCADE")
    title: str = Field(max_length=255)
    # Relationships with cascade delete
    ingredients: list["RecipeIngredient"] = Relationship(back_populates="recipe", cascade_delete=True)
```

### Frontend: React + TypeScript + TanStack Router + shadcn/ui
- Routes: `frontend/src/routes/` — file-based routing with TanStack Router
- Generated client: `frontend/src/client/` — auto-generated from backend OpenAPI (never edit manually)
- Components: `frontend/src/components/` — shadcn/ui + custom components
- Package manager: npm (see `frontend/package.json`)

### External Integration: Mistral API
- Client: `backend/app/core/mistral_client.py` — `MistralRecipeExtractorClient` class
- **Important**: Uses `response_format` parameter with structured JSON schema (`RECIPE_EXTRACTION_SCHEMA`)
- Service layer: `backend/app/services/recipe_extraction.py` — orchestrates extraction + caching

## 3. Developer workflows & commands

### Backend (from repo root or `backend/`)
```bash
# Tests with coverage report
cd backend && ./scripts/test.sh

# Lint (ruff + mypy)
cd backend && ./scripts/lint.sh

# Format (ruff format)
cd backend && ./scripts/format.sh

# Create Alembic migration (after model changes)
cd backend
alembic revision --autogenerate -m "feat(scope): description"
# Edit the generated file in backend/app/alembic/versions/
# Then apply: alembic upgrade head
```

### Frontend (from repo root or `frontend/`)
```bash
cd frontend

# Install dependencies
npm install

# Dev server (with hot reload)
npm run dev

# Build for production
npm run build

# Regenerate TypeScript client from backend OpenAPI
npm run generate-client
# (requires backend running at http://localhost:8000)

# E2E tests with Playwright
npm run test
npm run test:ui  # with UI
```

### Docker Compose (full stack)
```bash
# Start all services (backend, frontend, db, adminer)
docker compose up --build

# Backend: http://localhost:8000
# Frontend: http://localhost:3000 (dev) or :80 (prod build)
# PostgreSQL: localhost:5432
# Adminer: http://localhost:8080
```

## 4. Project conventions & patterns (do this, not that)

### Models & Database
- ✅ **Use `SQLModel`** for all DB models — combines ORM + validation
- ✅ **UUID primary keys** everywhere: `id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)`
- ✅ **Timezone-aware timestamps**: `created_at: datetime = Field(default_factory=get_datetime_utc, sa_type=DateTime(timezone=True))`
- ✅ **Foreign keys with cascade**: `Field(foreign_key="user.id", ondelete="CASCADE")`
- ✅ **JSONB for flexible metadata**: `cuisine_tags: list[str] | None = Field(default=None, sa_type=JSONB)`
- ❌ Don't use raw SQLAlchemy models — SQLModel gives you both ORM + Pydantic

### CRUD Layer (`backend/app/crud.py`)
- Pattern: One function per operation (create/get/update/delete)
- Example naming: `create_recipe()`, `get_recipe()`, `update_recipe()`, `delete_recipe()`
- Always accept `session: Session` as first param
- Return ORM instances (e.g., `Recipe`) not dicts

### Service Layer (`backend/app/services/`)
- Business logic lives here, not in routes
- Example: `RecipeExtractionService` orchestrates Mistral calls, caching, validation
- Services receive dependencies (e.g., `mistral_client`) via constructor
- Always use async/await for I/O operations (Mistral API calls)

### API Routes (`backend/app/api/routes/`)
- Pattern: Use dependency injection for `SessionDep`, `CurrentUser`
- Convert ORM models to "Public" response models: `_recipe_to_public(recipe: Recipe) -> RecipePublic`
- Example from `recipes.py`:
```python
@router.get("/{recipe_id}", response_model=RecipePublic)
def read_recipe(
    recipe_id: uuid.UUID, session: SessionDep, current_user: CurrentUser
) -> RecipePublic:
    recipe = crud.get_recipe(session=session, recipe_id=recipe_id)
    if not recipe or recipe.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return _recipe_to_public(recipe)
```

### Mistral Integration
- ✅ **Use structured output**: `response_format` parameter with JSON schema (see `RECIPE_EXTRACTION_SCHEMA`)
- ✅ **Cache extraction results**: Check `ExtractionCache` before calling Mistral API (see `recipe_extraction.py`)
- ✅ **Low temperature for extraction**: `temperature=0.1` for deterministic outputs
- ✅ **Validate extracted data**: Check required fields before saving
- ❌ Don't parse JSON from markdown fences — `response_format` guarantees clean JSON

### Testing Patterns
- Fixtures: Use `db: Session`, `client: TestClient`, `superuser_token_headers` from `tests/conftest.py`
- Helper functions: `tests/utils/` has `create_random_user()`, `create_random_recipe()`, etc.
- Test naming: `test_<operation>_<scenario>()` (e.g., `test_create_recipe_with_ingredients`)
- Coverage target: Run `./scripts/test.sh` to generate HTML coverage report

## 5. Example workflow: Adding a new feature

**Scenario: Add "favorite" flag to recipes**

1. **Update model** (`backend/app/models.py`):
```python
class Recipe(RecipeBase, table=True):
    # ... existing fields ...
    favorite: bool = Field(default=False)
```

2. **Create Alembic migration**:
```bash
cd backend
alembic revision --autogenerate -m "feat(recipes): add favorite field"
# Edit backend/app/alembic/versions/<hash>_feat_recipes_add_favorite_field.py
alembic upgrade head
```

3. **Add CRUD operation** (`backend/app/crud.py`):
```python
def toggle_recipe_favorite(*, session: Session, recipe_id: uuid.UUID) -> Recipe:
    recipe = session.get(Recipe, recipe_id)
    if not recipe:
        raise ValueError("Recipe not found")
    recipe.favorite = not recipe.favorite
    session.add(recipe)
    session.commit()
    session.refresh(recipe)
    return recipe
```

4. **Add route** (`backend/app/api/routes/recipes.py`):
```python
@router.patch("/{recipe_id}/favorite", response_model=RecipePublic)
def toggle_favorite(recipe_id: uuid.UUID, session: SessionDep, current_user: CurrentUser):
    recipe = crud.toggle_recipe_favorite(session=session, recipe_id=recipe_id)
    # ... check ownership, return _recipe_to_public(recipe)
```

5. **Add tests** (`backend/tests/crud/test_recipe.py`):
```python
def test_toggle_recipe_favorite(db: Session) -> None:
    user = create_random_user(db)
    recipe = create_random_recipe(db, owner_id=user.id)
    assert recipe.favorite is False
    updated = crud.toggle_recipe_favorite(session=db, recipe_id=recipe.id)
    assert updated.favorite is True
```

6. **Run tests**:
```bash
cd backend && ./scripts/test.sh
cd backend && ./scripts/lint.sh
```

7. **Regenerate frontend client**:
```bash
cd frontend && npm run generate-client
```

## 6. Testing & CI expectations
- **TDD encouraged**: Write failing test → implement → test passes
- **Mock external APIs**: Use `unittest.mock.AsyncMock` for Mistral calls in tests
- **Session fixture**: Use `db: Session` fixture from `conftest.py` — automatically cleans up after tests
- **Coverage**: Aim for >80% — view HTML report at `backend/htmlcov/index.html`

## 7. Commit conventions
- Branch naming: `feat/<short-desc>`, `fix/<short-desc>`, `refactor/<short-desc>`
- Commit format: `type(scope): description` (e.g., `feat(recipes): add favorite toggle endpoint`)
- Scopes: `recipes`, `extraction`, `mistral`, `frontend`, `docs`, `tests`, `infra`
- Example multi-line commit:
```
refactor(mistral): use response_format for structured JSON output

- Add RECIPE_EXTRACTION_SCHEMA with strict JSON schema
- Replace manual JSON cleaning with json.loads()
- Update prompts to follow Mistral best practices
- Add test verification for response_format parameter
```

## 8. Key files reference (quick index)

### Backend Core
- `backend/app/main.py` — FastAPI app entry point
- `backend/app/models.py` — SQLModel definitions (all DB tables)
- `backend/app/crud.py` — Database operations layer
- `backend/app/api/deps.py` — Dependency injection (SessionDep, CurrentUser)
- `backend/app/core/config.py` — Settings with Pydantic (from .env)
- `backend/app/core/db.py` — Database engine & session management
- `backend/app/core/mistral_client.py` — Mistral API client with structured outputs
- `backend/app/services/recipe_extraction.py` — Extraction orchestration + caching

### Backend Infrastructure
- `backend/app/alembic/versions/*.py` — Database migrations (chronological order)
- `backend/scripts/*.sh` — Test, lint, format, prestart scripts
- `backend/pyproject.toml` — Python dependencies (pip/uv) + tool configs (ruff, mypy)

### Frontend
- `frontend/src/main.tsx` — React app entry
- `frontend/src/routes/` — TanStack Router file-based routes
- `frontend/src/client/` — Generated TypeScript client (don't edit)
- `frontend/package.json` — npm dependencies & scripts
- `frontend/openapi-ts.config.ts` — Client generation config

### Testing
- `backend/tests/conftest.py` — Pytest fixtures (db, client, auth headers)
- `backend/tests/utils/` — Test helper functions (create_random_user, etc.)
- `backend/tests/crud/test_recipe.py` — Recipe CRUD unit tests
- `backend/tests/api/routes/test_recipes.py` — Recipe API integration tests

### Documentation
- `docs/ROADMAP.md` — Implementation phases, progress tracking, API specs
- `docs/ARCHITECTURE.md` — System design, data flows, tech decisions
- `docs/MISTRAL_INTEGRATION.md` — Prompt engineering, cost optimization, error handling

## 9. Safety & security notes
- ❌ **Never commit API keys** — use `.env` only (gitignored)
- ✅ **Rate limit extraction endpoints** — prevent Mistral API abuse
- ✅ **User isolation**: All queries filtered by `owner_id` (current user)
- ✅ **Password security**: Argon2 (primary) + Bcrypt (fallback)
- ✅ **JWT tokens**: 8-day expiration, HS256 signing

## 10. If unsure, follow this checklist
1. Check `docs/ROADMAP.md` for current implementation phase
2. Run `cd backend && ./scripts/test.sh` to verify baseline passes
3. Look at similar existing code (e.g., `crud.py` for CRUD patterns)
4. Make incremental changes: model → migration → CRUD → route → tests
5. Run tests + lint before committing
6. If API changed, regenerate frontend client: `cd frontend && npm run generate-client`

---

**Questions or unclear patterns?** Check the docs or ask — this project prioritizes clarity and maintainability.
