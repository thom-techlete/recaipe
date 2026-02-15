# RecAIPe Architecture

**Last Updated:** 2026-02-15

## Overview

RecAIPe is built on a modern full-stack architecture with clear separation of concerns:

- **Frontend:** React + TypeScript with TanStack Router & TailwindCSS for a modern, responsive UI
- **Backend:** FastAPI with async Python for high performance and developer experience
- **Database:** PostgreSQL with Alembic for versioned migrations
- **Infrastructure:** Docker Compose with Caddy for local development and production deployment
- **AI Integration:** Mistral API for recipe extraction, normalization, and meal planning

---

## System Architecture

### High-Level Components

```
┌─────────────────────────────────────────────────────┐
│              User Interface Layer                    │
│                 (React/TypeScript)                  │
│  ├─ Pages (Recipes, MealPlan, ShoppingList)         │
│  ├─ Components (Cards, Forms, Filters)              │
│  ├─ Hooks (useRecipes, useMealPlans, etc)           │
│  └─ State (React Query for server state)            │
└──────────────────┬──────────────────────────────────┘
                   │
        HTTP/REST (JSON)
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│         API Layer (FastAPI)                          │
│  ├─ Route Handlers (/api/v1/recipes, etc)           │
│  ├─ Request Validation (Pydantic)                   │
│  ├─ Authentication (JWT)                            │
│  ├─ Error Handling & Logging                        │
│  └─ OpenAPI Schema Generation                       │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│       Business Logic Layer (Services)               │
│  ├─ RecipeService (CRUD, validation)                │
│  ├─ RecipeExtractionService (all parsers)           │
│  ├─ MealPlanningService (AI generation)             │
│  ├─ IngredientService (normalization, search)       │
│  ├─ SearchService (full-text search)                │
│  └─ ShoppingListService (generation, export)        │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│      Data Access Layer (Repositories/CRUD)          │
│  ├─ RecipeRepository                                │
│  ├─ IngredientRepository                            │
│  ├─ MealPlanRepository                              │
│  ├─ ShoppingListRepository                          │
│  └─ UserRepository                                  │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│        Database Layer (PostgreSQL)                  │
│  ├─ Tables (Users, Recipes, Ingredients, etc)       │
│  ├─ Relationships & Constraints                     │
│  ├─ Indexes & Query Optimization                    │
│  └─ Migrations (Alembic)                            │
└─────────────────────────────────────────────────────┘
                   │
                   ▼
         External APIs
         ├─ Mistral (LLM, Vision, OCR)
         ├─ YouTube API (video metadata)
         └─ Third-party recipe sites (schema.org)
```

---

## Technology Decisions

### Backend Framework: FastAPI

**Why FastAPI?**
- Built-in OpenAPI schema generation for automatic TypeScript client generation
- Async/await support for non-blocking I/O (critical for Mistral API calls)
- Automatic request validation with Pydantic
- Excellent developer experience with auto-reloading
- Type hints provide IDE support and self-documenting code
- Industry-standard for modern Python web APIs

**Alternative Considered:** Django REST Framework
- ❌ More heavyweight, synchronous by default
- ❌ Slower for high I/O scenarios (Mistral API calls)

### Database: PostgreSQL + SQLModel

**Why SQLModel?**
- Combines SQLAlchemy (ORM) + Pydantic (validation) in one model
- Single source of truth for database schema and API schemas
- Type safety end-to-end
- Automatic validation on database operations
- OpenAPI schema auto-generation for all models

**Key Features Used:**
- UUID primary keys (better for distributed systems)
- Relationships with cascade delete
- JSON fields for flexible metadata
- Full-text search support
- JSONB indexing for complex queries

### Frontend Framework: React + TanStack Router

**Why React?**
- Ecosystem maturity and community support
- Component reusability with hooks
- Performance optimization with memo/useMemo
- Wide library support (React Query, React Hook Form, etc)

**Why TanStack Router?**
- Modern file-based routing (instead of react-router manually defined routes)
- Type-safe route definitions
- Built-in code splitting and lazy loading
- Better performance than older routing libraries

**State Management Strategy:**
- **Server State:** React Query (API responses, caching)
- **Local UI State:** React useState/hooks
- **Form State:** React Hook Form with Zod validation
- **Global State:** React Context (minimal, only when needed)

### UI Library: shadcn/ui + TailwindCSS

**Why shadcn/ui?**
- Built on Radix UI (unstyled, accessible primitives)
- Styled with TailwindCSS (highly customizable)
- Copy-paste components (not a npm package, so full control)
- Modern design out of the box
- Excellent accessibility

### API Documentation & Client Generation

**OpenAPI Schema → TypeScript Client:**

```
FastAPI (Automatic)
    ↓
GET /openapi.json (OpenAPI 3.0 schema)
    ↓
@hey-api/openapi-ts (Code generator)
    ↓
src/client/
├── services/  (Generated API methods with types)
├── schemas/   (Generated TypeScript types)
└── core/      (HTTP client setup)
```

**Benefit:** Frontend always in sync with backend API changes; full type safety

---

## API Design

### Versioning

All endpoints follow `/api/v1/` prefix for future versioning capability.

### Response Format

All API responses follow a consistent structure:

```json
{
  "data": {...},        // Main response payload
  "meta": {             // Pagination info
    "total": 100,
    "page": 1,
    "page_size": 20
  },
  "error": null         // Only if error occurs
}
```

Or on error:

```json
{
  "data": null,
  "error": {
    "code": "RECIPE_NOT_FOUND",
    "message": "Recipe with ID xyz not found",
    "status": 404
  }
}
```

### Authentication

JWT tokens issued at login, stored in `Authorization: Bearer <token>` header.

**Token Claims:**
- `sub` (subject): User ID
- `exp` (expiration): Unix timestamp (8 days from issue)
- `iat` (issued at): Unix timestamp
- `type`: "access" (for future refresh token support)

---

## Database Design Principles

### Key Decisions

1. **UUID Primary Keys**
   - Better privacy (not sequential)
   - Suitable for distributed systems
   - Can be generated client-side if needed

2. **Timezone-Aware Timestamps**
   - All times in UTC stored as `TIMESTAMP WITH TIME ZONE`
   - Prevents timezone-related bugs
   - Client converts to local timezone for display

3. **Cascade Delete**
   - User deletion cascades to recipes, meal plans, shopping lists
   - Maintains referential integrity

4. **JSONB Fields**
   - Used for flexible metadata (tags, dietary info, preferences)
   - Searchable and indexable in PostgreSQL
   - Allows evolution without schema changes

5. **Normalized Ingredient References**
   - `ingredient` table for standard ingredient DB
   - `recipe_ingredient` join table with quantities/units
   - Enables ingredient-based search and substitution

### Schema Layers

**Layer 1: User Management**
- `user` - Authentication and profile
- `user_preferences` - Dietary restrictions, allergies, cuisines

**Layer 2: Recipe Storage**
- `recipe` - Normalized recipe data
- `recipe_instruction` - Step-by-step instructions
- `recipe_ingredient` - Ingredients with quantities

**Layer 3: Meal Planning**
- `meal_plan` - Weekly/multi-day plans
- `meal_plan_item` - Individual meals within plan

**Layer 4: Shopping**
- `shopping_list` - Generated from meal plans
- `shopping_list_item` - Items with quantities and checkboxes

**Layer 5: Infrastructure**
- `ingredient` - Normalized ingredient database
- `extraction_cache` - Cached extraction results
- `extraction_method` - Available parser versions

---

## Service Layer Architecture

### RecipeService

Handles all recipe business logic:

```python
class RecipeService:
    def create_recipe(self, recipe_data: RecipeCreate, user_id: UUID) -> Recipe
    def get_recipe(self, recipe_id: UUID, user_id: UUID) -> Recipe
    def list_recipes(self, user_id: UUID, skip: int, limit: int) -> list[Recipe]
    def update_recipe(self, recipe_id: UUID, recipe_data: RecipeUpdate) -> Recipe
    def delete_recipe(self, recipe_id: UUID, user_id: UUID) -> None
    def search_recipes(self, query: str, filters: SearchFilters, user_id: UUID) -> list[Recipe]
```

### RecipeExtractionService

Dispatches to appropriate parser based on input type:

```python
class RecipeExtractionService:
    async def extract_from_text(self, text: str) -> RecipeExtracted
    async def extract_from_url(self, url: str) -> RecipeExtracted
    async def extract_from_youtube(self, video_url: str) -> RecipeExtracted
    async def extract_from_image(self, image_bytes: bytes) -> RecipeExtracted
```

### MealPlanningService

AI-powered meal plan generation:

```python
class MealPlanningService:
    async def generate_meal_plan(
        self, 
        preferences: UserPreferences,
        available_recipes: list[Recipe],
        days: int = 7
    ) -> MealPlanGenerated
```

### IngredientService

Normalization and search:

```python
class IngredientService:
    async def normalize_ingredient(self, text: str) -> IngredientNormalized
    def search_ingredients(self, query: str) -> list[Ingredient]
    def get_suggestions(self, partial_text: str) -> list[str]
```

---

## Data Flow Examples

### Recipe Creation Flow

```
User Action: "Add Recipe from Text"
    ↓
Frontend: POST /api/v1/recipes/parse/text {text: "..."}
    ↓
Backend: RecipeExtractionService.extract_from_text()
    ↓
Check ExtractionCache (same text hash exists?)
    ├─ YES: Return cached extraction
    └─ NO: Call Mistral API
    ↓
Validate extracted data (required fields)
    ↓
IngredientService.normalize_ingredients()
    ↓
RecipeRepository.create_recipe()
    ├─ Create Recipe record
    ├─ Create RecipeInstruction records
    ├─ Create RecipeIngredient join records
    └─ Store in ExtractionCache
    ↓
Return RecipePublic DTO
    ↓
Frontend: Store in React Query cache + redirect to recipe detail
```

### Meal Plan Generation Flow

```
User Action: "Generate Meal Plan"
    ↓
Frontend: POST /api/v1/meal-plans/generate {preferences: {...}}
    ↓
Backend: MealPlanningService.generate_meal_plan()
    ↓
Build LLM context:
├─ User preferences (dietary, allergies, cuisines)
├─ Available recipes from database
└─ Variety constraints
    ↓
Call Mistral API with meal planning prompt
    ↓
LLM returns meal suggestions for 7 days
    ↓
Validation:
├─ All recipes exist in DB
├─ Recipes respect dietary restrictions
└─ Variety requirements met
    ↓
MealPlanRepository.create_meal_plan()
    ├─ Create MealPlan record
    ├─ Create MealPlanItem records (one per meal)
    └─ Generate ShoppingList
    ↓
ShoppingListService.generate_from_meal_plan()
    ├─ Aggregate ingredients from all selected recipes
    ├─ Sum quantities by ingredient
    ├─ Create ShoppingList + ShoppingListItem records
    └─ Calculate total items
    ↓
Return MealPlanPublic + ShoppingListPublic
    ↓
Frontend: Display meal plan calendar + shopping list
```

---

## Error Handling Strategy

### Backend Error Response Format

```python
class APIError(Exception):
    code: str              # Machine-readable code
    message: str           # Human-readable message
    status_code: int       # HTTP status code
    details: dict = {}     # Optional details

# Example:
raise APIError(
    code="RECIPE_NOT_FOUND",
    message="Recipe with ID 'xyz' not found",
    status_code=404,
    details={"recipe_id": "xyz"}
)
```

### Frontend Error Handling

```typescript
// React Query automatically handles HTTP errors
const { data, isError, error } = useQuery({
  queryKey: ['recipe', id],
  queryFn: () => api.getRecipe(id),
  retry: 1,  // Retry once on failure
})

// Show error toast
if (isError) {
  showErrorToast(error.response?.data?.error?.message)
}
```

---

## Security Considerations

### Authentication & Authorization

1. **JWT Tokens**
   - Signed with HS256
   - 8-day expiration
   - Cannot be revoked (use logout on frontend only)

2. **Password Security**
   - Primary: Argon2 (modern, resistant to GPU attacks)
   - Fallback: Bcrypt (for backward compatibility)
   - Auto-upgrade to Argon2 on next login

3. **User Isolation**
   - All queries filtered by `owner_id` (current user)
   - Recipes not shared unless explicitly set to public
   - Meal plans & shopping lists completely private

### Input Validation

1. **Pydantic Models**
   - Automatic validation on all requests
   - Type checking
   - Custom validators for complex logic

2. **URL Validation**
   - No local file:// URLs allowed
   - Domain whitelist for recipe websites (future)

3. **File Upload Security**
   - Image size limits (max 10MB)
   - Allowed MIME types only (JPEG, PNG, WebP)
   - Virus scanning (future)

### API Security

- CORS configured for frontend domain only
- Rate limiting on extraction endpoints (prevent Mistral abuse)
- Request logging for audit trail
- HTTPS only (enforced by Caddy)

---

## Performance Optimization

### Backend Optimization

1. **Database**
   - Connection pooling (asyncpg)
   - Query optimization with indexes
   - Pagination for large result sets

2. **Caching**
   - Extraction cache (avoid re-parsing)
   - HTTP cache headers on GET endpoints
   - Redis could be added for session/query caching

3. **Async Processing**
   - All I/O operations non-blocking
   - Background tasks for heavy operations (future)

### Frontend Optimization

1. **Code Splitting**
   - TanStack Router automatic route splitting
   - Lazy load components
   - Suspense boundaries for async data

2. **React Query**
   - Automatic caching
   - Background refetching
   - Stale-while-revalidate pattern

3. **Bundle Optimization**
   - Vite tree-shaking
   - Biome minification
   - CSS purging with TailwindCSS

---

## Monitoring & Observability

### Logging

```python
# Backend: Structured logging
import logging
logger = logging.getLogger(__name__)

logger.info("Recipe created", extra={
    "recipe_id": recipe.id,
    "user_id": user.id,
    "extraction_method": "text_parser"
})
```

### Error Tracking (Optional)

```python
# Sentry integration (already in template)
import sentry_sdk

sentry_sdk.init(
    dsn=settings.SENTRY_DSN,
    traces_sample_rate=1.0,
    profiles_sample_rate=1.0
)
```

### Metrics

Track:
- API response times
- Mistral API call success rate
- Database query performance
- Cache hit rates

---

## Deployment Considerations

### Development (Local)

```
Docker Compose + Caddy (localhost)
  ├─ Backend: http://localhost:8000
  ├─ Frontend: http://localhost:3000 (dev server) or http://localhost:80
  └─ PostgreSQL: localhost:5432
```

### Production

```
Docker Compose + Caddy (Domain)
  ├─ API: https://api.example.com
  ├─ Frontend: https://example.com
  ├─ Let's Encrypt SSL: Auto-renewed
  └─ PostgreSQL: Managed volume + backups
```

### Scaling Considerations

If scaling needed:
1. Move to managed PostgreSQL (AWS RDS, etc)
2. Add Redis for caching
3. Background job queue (Celery) for heavy extraction
4. CDN for static frontend assets
5. Separate backend instances behind load balancer

---

## Related Documents

- [RECIPE_MODEL.md](RECIPE_MODEL.md) - Detailed database schema
- [RECIPE_EXTRACTION.md](RECIPE_EXTRACTION.md) - Extraction methods & Mistral integration
- [API_GUIDE.md](API_GUIDE.md) - Endpoint specifications
- [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md) - Setup & development workflow
