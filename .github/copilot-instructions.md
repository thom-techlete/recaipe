# Copilot / AI Agent Instructions for Recaipe

Purpose: give an AI coding agent the minimal, repository-specific knowledge needed to be productive immediately.

1. Read these docs first (single source of truth)
   - `docs/ROADMAP.md` — implementation phases and API surface (start here)
   - `docs/ARCHITECTURE.md` — high-level architecture, service boundaries, dataflow
   - `docs/MISTRAL_INTEGRATION.md` — LLM/OCR prompts, client patterns, and mocking guidance

2. Big-picture architecture (what you must keep in mind)
   - Backend: `backend/app/` (FastAPI + SQLModel). Models live in `backend/app/models.py` and use UUID PKs.
   - API routes: `backend/app/api/routes/` — add endpoints here following existing patterns.
   - DB migrations: `backend/app/alembic/versions/` (use Alembic revisions for schema changes).
   - Frontend: `frontend/src/` (React + TypeScript + TanStack Router). The frontend consumes the backend OpenAPI.
   - OpenAPI → TypeScript client: backend exposes `/openapi.json`; generate client with `@hey-api/openapi-ts` (see docs).

3. Developer workflows & commands (what to run)
   - Backend tests / lint / format:
     ```bash
     cd backend
     ./scripts/test.sh
     ./scripts/lint.sh
     ./scripts/format.sh
     ```
   - Frontend dev / build / regenerate client:
     ```bash
     cd frontend
     npm install
     npm run dev        # start dev server
     # regenerate TS client from backend OpenAPI (example):
     npx @hey-api/openapi-ts generate --input http://localhost:8000/openapi.json --output src/client
     ```
   - Docker compose (local): `docker compose up --build` (files at repo root: `compose.yml`, `compose.override.yml`).

4. Project conventions & patterns (do this, not that)
   - Models: use `SQLModel` classes for DB models and Pydantic validation in one place.
   - IDs: use UUID primary keys everywhere — generate with `uuid4()` when needed.
   - API schema: rely on FastAPI's OpenAPI generation; keep route `response_model` types in sync with models.
   - Migrations: always create an Alembic revision in `backend/app/alembic/versions/` when changing models.
   - Tests: prefer small unit tests using existing fixtures in `tests/conftest.py`; integration tests should use test DB fixtures.
   - Mistral calls: scaffold the client (`backend/app/core/mistral_client.py`) but mock external LLM/vision calls in tests — see `docs/MISTRAL_INTEGRATION.md`.

5. How to add a recipe model safely (example workflow)
   - Edit `backend/app/models.py` to add `Recipe` SQLModel.
   - Add validators / response models if needed.
   - Create Alembic revision: `alembic revision --autogenerate -m "feat(recipes): add Recipe model"` and place under `backend/app/alembic/versions/`.
   - Add unit tests in `tests/crud/test_recipe.py` and API tests in `tests/api/routes/test_recipes.py` using fixtures.
   - Run `./scripts/test.sh` and `./scripts/lint.sh` before committing.

6. Testing & CI expectations
   - TDD encouraged: write failing tests first, implement minimal code to pass.
   - Mock all external APIs (Mistral, YouTube) for unit/integration tests.
   - Use the repo's test fixtures in `tests/` (conftest provides DB and client fixtures).

7. Commit, branch, PR conventions
   - Branch name: `feat/<short-desc>` or `fix/<short-desc>`.
   - Commit message format: `type(scope): short description` (e.g., `feat(recipes): add Recipe model and migration`).
   - Small atomic commits; include tests in the same PR.

8. Files to reference when making changes (quick index)
   - Backend entry & config: `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/core/db.py`
   - Models: `backend/app/models.py`
   - Routes: `backend/app/api/routes/` (follow existing route structure)
   - Alembic: `backend/app/alembic/` + `backend/app/alembic/versions/`
   - Tests: `tests/`, `tests/conftest.py`
   - Frontend client: `frontend/src/client` (generated), `frontend/package.json`
   - Docs & roadmap: `docs/ROADMAP.md`, `docs/ARCHITECTURE.md`, `docs/MISTRAL_INTEGRATION.md`

9. Safety notes & rate limits
   - Never commit real API keys. Use `.env` and `.env.example` only.
   - Extraction endpoints must be protected with rate limiting and mocks in CI.

10. If unsure, do this in order
   1. Read `docs/ROADMAP.md` (phase to work on).
   2. Run the baseline tests (`backend/scripts/test.sh`).
   3. Make one small edit (model + tests) and run tests again.
   4. Create Alembic revision and run DB migration in test environment.
   5. Regenerate OpenAPI + TypeScript client if the API changed.

Please ask for clarification if any doc references are out-of-date.
