# RecAIPe - AI-Driven Recipe Platform Roadmap

**Project Status**: Phase 1 — In Progress  
**Last Updated**: 2026-02-15  
**Version**: 1.0

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Technology Stack](#technology-stack)
3. [Architecture](#architecture)
4. [Database Schema](#database-schema)
5. [Implementation Phases](#implementation-phases)
6. [API Endpoints](#api-endpoints)
7. [Frontend Components & Pages](#frontend-components--pages)
8. [UI/UX Design Principles](#uiux-design-principles)
9. [Mistral Integration Strategy](#mistral-integration-strategy)
10. [Infrastructure Changes](#infrastructure-changes)
11. [Testing Strategy](#testing-strategy)
12. [Progress Tracking](#progress-tracking)

---

## Project Overview

**RecAIPe** is a personal AI-driven recipe management and meal planning platform that:

- **Extracts recipes** from multiple sources (URLs, YouTube videos, cookbook photos, raw text) with automatic ingredient/instruction parsing
- **Stores recipes** in a normalized, searchable database with metadata (ingredients, instructions, dietary info, tags)
- **Enables recipe discovery** through intelligent search, filtering, and personalized recommendations
- **Generates weekly meal plans** based on user preferences, dietary restrictions, and available ingredients
- **Produces shopping lists** automatically from selected recipes with optional export (CSV, PDF)
- **Gradually rolls out** recipe parsing methods incrementally as new extraction capabilities are built

---

## Technology Stack

### Backend
- **FastAPI 0.114.2+** - Modern async Python web framework
- **SQLModel 0.0.21+** - Type-safe ORM combining SQLAlchemy + Pydantic
- **PostgreSQL 18** - Relational database
- **Alembic 1.12.1+** - Database migrations
- **Mistral API** - LLM for recipe parsing & OCR
- **Pydantic 2.0+** - Data validation & OpenAPI schema generation
- **JWT (HS256)** - Authentication
- **Argon2/Bcrypt** - Password hashing

### Frontend
- **React 19.1.1** - UI framework
- **TypeScript 5.9.3** - Type safety
- **Vite 7.3.0** - Build tool
- **TanStack Router 1.157.3** - File-based routing
- **TanStack React Query 5.90.20** - Data fetching & caching
- **TailwindCSS 4.1.17** - Styling
- **shadcn/ui** - Modern UI components
- **Zod 4.3.6** - Schema validation
- **React Hook Form 7.68.0** - Form management
- **Sonner 2.0.7** - Toast notifications

### LLM & Extraction
- **Mistral API** - Recipe parsing, OCR, ingredient normalization, meal planning
- **Result Caching** - In-database caching of extraction results to minimize API calls

### Infrastructure
- **Docker & Docker Compose** - Containerization
- **Caddy** - Reverse proxy/SSL (replacing Traefik)
- **Mailcatcher** - Email testing (local development)

### API Documentation & Client Generation
- **FastAPI OpenAPI Schema** - Auto-generated at `GET /openapi.json`
- **@hey-api/openapi-ts** - Generates TypeScript client from OpenAPI schema
- **Swagger UI** - Interactive API documentation

---

## Architecture

### High-Level Design

```
┌─────────────────────────────────────────────────────┐
│                Frontend (React/Vite)                 │
│  ┌──────────────────────────────────────────────┐   │
│  │  Pages: Recipes, Meal Plan, Shopping List   │   │
│  │  Components: RecipeCard, SearchBar, Filter  │   │
│  │  Hooks: useRecipes, useMealPlan, useCart    │   │
│  └──────────────────────────────────────────────┘   │
│                       ↕ (TypeScript API Client)      │
└─────────────────────────────────────────────────────┘
                           ↕ (HTTP/REST)
┌─────────────────────────────────────────────────────┐
│         Backend (FastAPI) - Port 8000               │
│  ┌──────────────────────────────────────────────┐   │
│  │  API Routes:                                 │   │
│  │  ├─ /api/v1/recipes (CRUD + search)          │   │
│  │  ├─ /api/v1/recipes/parse (extraction)       │   │
│  │  ├─ /api/v1/meal-plans (generation)          │   │
│  │  ├─ /api/v1/shopping-lists (export)          │   │
│  │  ├─ /api/v1/users (profile, preferences)     │   │
│  │  └─ /api/v1/admin (system settings)          │   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │  Services:                                   │   │
│  │  ├─ RecipeExtractionService (Mistral)        │   │
│  │  ├─ MealPlanningService (LLM-powered)        │   │
│  │  ├─ IngredientNormalizationService           │   │
│  │  └─ SearchService                            │   │
│  └──────────────────────────────────────────────┘   │
│                       ↕ (SQL)                        │
└─────────────────────────────────────────────────────┘
                           ↕
┌─────────────────────────────────────────────────────┐
│     PostgreSQL Database (Port 5432)                │
│  ├─ Users (profiles, preferences)                 │
│  ├─ Recipes (normalized data + raw content)       │
│  ├─ Ingredients (normalized ingredient DB)        │
│  ├─ RecipeIngredients (mapping with quantities)   │
│  ├─ MealPlans (weekly plans + metadata)           │
│  ├─ ShoppingLists (generated from meal plans)     │
│  ├─ ExtractionCache (avoid re-parsing)            │
│  └─ ExtractionMethods (tracks available methods)  │
└─────────────────────────────────────────────────────┘
                           ↕
                    Mistral API
                 (LLM + OCR calls)
```

### Data Flow: Recipe Extraction

```
User Input (URL/Text/Image) 
         ↓
Determine Format → URL Parser / Text Parser / OCR Parser
         ↓
Check ExtractionCache (avoid re-parsing)
         ↓
Call Mistral API with Structured Prompt
         ↓
Validate & Normalize Output
         ↓
Store in DB (Recipe + Ingredients + Cache)
         ↓
Return RecipePublic DTO
```

### Data Flow: Meal Planning

```
User Preferences (# of meals, dietary, cuisines, ingredients)
         ↓
Call Mistral Meal Planning API with user context
         ↓
LLM generates weekly menu (7 days × meals)
         ↓
Recipe selection logic (prefer user's recipes if available)
         ↓
Store MealPlan in DB
         ↓
Auto-generate ShoppingList from ingredients
         ↓
Return MealPlanPublic + shopping list items
```

---

## Database Schema

### Core Tables

#### `user`
```sql
-- Extends existing user model
user_id UUID PRIMARY KEY
email VARCHAR(255) UNIQUE NOT NULL
full_name VARCHAR(255)
hashed_password VARCHAR(255)
is_active BOOLEAN DEFAULT TRUE
is_superuser BOOLEAN DEFAULT FALSE
created_at TIMESTAMP WITH TIME ZONE
updated_at TIMESTAMP WITH TIME ZONE

-- Preferences (serialized JSON or separate table)
dietary_restrictions JSONB  -- ["vegetarian", "vegan", "gluten-free", ...]
allergies JSONB             -- ["peanuts", "shellfish", ...]
preferred_cuisines JSONB    -- ["italian", "asian", "mexican", ...]
preferred_cook_time_max INT -- minutes
```

#### `recipe`
```sql
recipe_id UUID PRIMARY KEY
owner_id UUID NOT NULL FOREIGN KEY → user.user_id
title VARCHAR(255) NOT NULL
description TEXT
source_url VARCHAR(512)  -- original URL if from online
source_type VARCHAR(50)  -- ["url", "youtube", "image_ocr", "text", "manual"]
raw_content TEXT         -- original recipe text (for re-parsing)
preparation_time_minutes INT
cooking_time_minutes INT
servings INT
difficulty_level VARCHAR(20)  -- ["easy", "medium", "hard"]
cuisine_tags JSONB  -- ["italian", "mediterranean", ...]
dietary_tags JSONB  -- ["vegetarian", "vegan", "gluten-free", ...]
user_notes TEXT
is_public BOOLEAN DEFAULT FALSE  -- for future social features
favorite BOOLEAN DEFAULT FALSE
extraction_method VARCHAR(50)  -- which parsing method was used
extraction_date TIMESTAMP WITH TIME ZONE
created_at TIMESTAMP WITH TIME ZONE
updated_at TIMESTAMP WITH TIME ZONE

-- Full-text search index on title, description, tags
```

#### `ingredient`
```sql
ingredient_id UUID PRIMARY KEY
name VARCHAR(255) UNIQUE NOT NULL  -- normalized name (e.g., "olive oil")
category VARCHAR(50)  -- ["produce", "dairy", "meat", "pantry", ...]
calories_per_unit DECIMAL(8,2)
unit_type VARCHAR(50)  -- standardized unit (g, ml, pieces, etc.)
is_common BOOLEAN  -- track frequently used ingredients
```

#### `recipe_ingredient`
```sql
recipe_ingredient_id UUID PRIMARY KEY
recipe_id UUID NOT NULL FOREIGN KEY → recipe.recipe_id
ingredient_id UUID NOT NULL FOREIGN KEY → ingredient.ingredient_id
quantity DECIMAL(10,2)
unit VARCHAR(50)  -- "grams", "ml", "cup", "tablespoon", etc.
notes VARCHAR(255)  -- optional notes (e.g., "finely chopped")
sequence_order INT  -- order in ingredients list

UNIQUE(recipe_id, ingredient_id)
```

#### `recipe_instruction`
```sql
instruction_id UUID PRIMARY KEY
recipe_id UUID NOT NULL FOREIGN KEY → recipe.recipe_id
step_number INT
instruction_text TEXT NOT NULL
duration_minutes INT  -- optional, if specified
sequence_order INT
```

#### `extraction_cache`
```sql
cache_id UUID PRIMARY KEY
source_hash VARCHAR(64)  -- SHA-256 hash of input (URL/text)
extraction_method VARCHAR(50)  -- which parser was used
extracted_data JSONB  -- raw Mistral output
recipe_id UUID FOREIGN KEY → recipe.recipe_id  -- which recipe was created
created_at TIMESTAMP WITH TIME ZONE
expires_at TIMESTAMP WITH TIME ZONE  -- TTL for cache invalidation

INDEX on (source_hash, extraction_method)
```

#### `meal_plan`
```sql
meal_plan_id UUID PRIMARY KEY
owner_id UUID NOT NULL FOREIGN KEY → user.user_id
start_date DATE NOT NULL
end_date DATE NOT NULL
name VARCHAR(255)
notes TEXT
created_at TIMESTAMP WITH TIME ZONE
generated_by_ai BOOLEAN  -- TRUE if generated by Mistral, FALSE if manual
```

#### `meal_plan_item`
```sql
meal_plan_item_id UUID PRIMARY KEY
meal_plan_id UUID NOT NULL FOREIGN KEY → meal_plan.meal_plan_id
day_of_week INT  -- 0-6 (Monday-Sunday)
meal_type VARCHAR(50)  -- ["breakfast", "lunch", "dinner", "snack"]
recipe_id UUID NOT NULL FOREIGN KEY → recipe.recipe_id
notes TEXT
sequence_order INT
```

#### `shopping_list`
```sql
shopping_list_id UUID PRIMARY KEY
owner_id UUID NOT NULL FOREIGN KEY → user.user_id
meal_plan_id UUID FOREIGN KEY → meal_plan.meal_plan_id  -- null if manual
created_from DATE  -- when this shopping list was generated
created_at TIMESTAMP WITH TIME ZONE
```

#### `shopping_list_item`
```sql
shopping_list_item_id UUID PRIMARY KEY
shopping_list_id UUID NOT NULL FOREIGN KEY → shopping_list.shopping_list_id
ingredient_id UUID NOT NULL FOREIGN KEY → ingredient.ingredient_id
total_quantity DECIMAL(10,2)
unit VARCHAR(50)
is_checked BOOLEAN DEFAULT FALSE  -- for checklist functionality
notes TEXT
priority INT  -- for sorting (grocery layout optimization)
```

#### `extraction_method` (tracking)
```sql
method_id UUID PRIMARY KEY
name VARCHAR(100) UNIQUE NOT NULL  -- e.g., "url_parser_v1", "image_ocr_v1"
description TEXT
is_active BOOLEAN DEFAULT TRUE
version VARCHAR(50)
created_at TIMESTAMP WITH TIME ZONE
deprecated_at TIMESTAMP WITH TIME ZONE  -- null if still in use
```

### Indexes for Performance

```sql
-- Recipe search & filtering
CREATE INDEX idx_recipe_owner_id ON recipe(owner_id);
CREATE INDEX idx_recipe_created_at ON recipe(created_at DESC);
CREATE INDEX idx_recipe_source_type ON recipe(source_type);
CREATE FULLTEXT INDEX idx_recipe_fulltext ON recipe(title, description);

-- Ingredient queries
CREATE INDEX idx_ingredient_category ON ingredient(category);
CREATE INDEX idx_recipe_ingredient_recipe_id ON recipe_ingredient(recipe_id);

-- Meal planning queries
CREATE INDEX idx_meal_plan_owner_date ON meal_plan(owner_id, start_date);
CREATE INDEX idx_meal_plan_item_meal_plan ON meal_plan_item(meal_plan_id);

-- Shopping list queries
CREATE INDEX idx_shopping_list_owner ON shopping_list(owner_id);
CREATE INDEX idx_shopping_list_item_list ON shopping_list_item(shopping_list_id);

-- Cache lookups
CREATE INDEX idx_extraction_cache_source_hash ON extraction_cache(source_hash, extraction_method);
```

---

## Implementation Phases

### Phase 1: Foundation & Infrastructure (Week 1-2)

**Goals:**
- Replace Traefik with Caddy
- Set up core recipe data models
- Create Mistral integration client
- Build basic recipe CRUD API

**Tasks:**
1. [ ] Update Docker Compose files (Caddy setup)
2. [x] Create Alembic migration: Recipe, Ingredient, RecipeIngredient tables
3. [x] Add SQLModel models in `models.py`
4. [x] Create `RecipeService` with Mistral API wrapper (scaffold)
5. [x] Create `RecipeRepository` (CRUD operations)
6. [x] Add `/api/v1/recipes` endpoints (GET list, GET by ID, CREATE, UPDATE, DELETE)
7. [ ] Implement basic recipe search endpoint
8. [ ] Update OpenAPI schema & regenerate TypeScript client
9. [x] Create documentation: `docs/ARCHITECTURE.md`, `docs/RECIPE_MODEL.md`

**API Endpoints:**
- `GET /api/v1/recipes` - List recipes (with pagination, filtering)
- `POST /api/v1/recipes` - Create recipe (manual entry)
- `GET /api/v1/recipes/{recipe_id}` - Get recipe details
- `PUT /api/v1/recipes/{recipe_id}` - Update recipe
- `DELETE /api/v1/recipes/{recipe_id}` - Delete recipe

**Frontend:**
- [ ] Create `src/routes/recipes.tsx` - Recipes list page with search/filter
- [ ] Create `src/components/RecipeCard.tsx` - Recipe display card
- [ ] Create `src/components/RecipeForm.tsx` - Manual recipe entry form
- [ ] Update types from OpenAPI schema

**Database Migrations:**
- [ ] Create `versions/001_initial_recipe_schema.py`
- [ ] Include all core tables defined in schema above

---

### Phase 2: Recipe Extraction - Text Parser (Week 3)

**Goals:**
- Extract recipes from plain text input
- Implement caching to avoid duplicate Mistral calls
- Build extraction validation & error handling

**Tasks:**
1. [ ] Create `TextRecipeExtractor` class
2. [ ] Implement Mistral prompt for text extraction
3. [ ] Create `ExtractionCache` model & repository
4. [ ] Add `/api/v1/recipes/parse/text` endpoint
5. [ ] Implement validation logic (required fields check)
6. [ ] Add error handling & logging
7. [ ] Create documentation: `docs/RECIPE_EXTRACTION.md`

**API Endpoints:**
- `POST /api/v1/recipes/parse/text` - Extract recipe from plain text

**Frontend:**
- [ ] Create `src/routes/recipes/add-from-text.tsx` - Text input form
- [ ] Add Sonner toast notifications for extraction feedback
- [ ] Show extraction progress indicator

**Example Prompt Structure:**
```
Extract recipe information from the following text:
[raw recipe text]

Return JSON with this exact structure:
{
  "title": "string",
  "description": "string",
  "servings": number,
  "preparation_time_minutes": number,
  "cooking_time_minutes": number,
  "difficulty_level": "easy|medium|hard",
  "ingredients": [
    {"name": "string", "quantity": number, "unit": "string", "notes": "string"}
  ],
  "instructions": [
    {"step": number, "text": "string", "duration_minutes": number}
  ],
  "cuisine_tags": ["string"],
  "dietary_tags": ["vegetarian"|"vegan"|...]
}

Validate that all required fields are present.
```

---

### Phase 3: Recipe Extraction - URL Parser (Week 4)

**Goals:**
- Extract recipes from URLs (blog posts, recipe websites)
- Handle common recipe website formats
- Detect structured data (JSON-LD, microdata)

**Tasks:**
1. [ ] Create `UrlRecipeExtractor` class
2. [ ] Implement schema.org Recipe JSON-LD detection
3. [ ] Implement fallback Mistral-based extraction for unstructured sites
4. [ ] Create `/api/v1/recipes/parse/url` endpoint
5. [ ] Handle network errors & timeouts gracefully
6. [ ] Add URL validation & security checks
7. [ ] Update documentation: `docs/RECIPE_EXTRACTION.md`

**API Endpoints:**
- `POST /api/v1/recipes/parse/url` - Extract recipe from URL

**Frontend:**
- [ ] Create `src/routes/recipes/add-from-url.tsx` - URL input form
- [ ] Show preview of detected recipe before saving
- [ ] Allow manual edits before confirming

**Extraction Logic:**
1. Fetch URL content
2. Check for JSON-LD structured data
3. If found → parse directly
4. If not found → send HTML to Mistral with extraction prompt
5. Return structured recipe data

---

### Phase 4: Recipe Extraction - YouTube Parser (Week 5)

**Goals:**
- Extract recipes from YouTube videos
- Get video metadata (title, channel, duration)
- Combine video info with transcript if available

**Tasks:**
1. [ ] Create `YoutubeRecipeExtractor` class
2. [ ] Integrate YouTube Data API (get video info, captions)
3. [ ] If captions available → extract from transcript
4. [ ] Fallback to Mistral-based extraction from video description
5. [ ] Create `/api/v1/recipes/parse/youtube` endpoint
6. [ ] Store video metadata in recipe
7. [ ] Update documentation

**API Endpoints:**
- `POST /api/v1/recipes/parse/youtube` - Extract recipe from YouTube URL

**Frontend:**
- [ ] Create `src/routes/recipes/add-from-youtube.tsx`
- [ ] Show video preview (title, thumbnail, channel)
- [ ] Display extracted recipe with manual edit option

---

### Phase 5: Recipe Extraction - Image OCR (Week 6)

**Goals:**
- Extract recipes from cookbook photos
- Use Mistral's vision capabilities for OCR + extraction

**Tasks:**
1. [ ] Create `ImageRecipeExtractor` class
2. [ ] Implement image upload & validation (size, format)
3. [ ] Call Mistral Vision API for text extraction
4. [ ] Post-process OCR output through recipe extraction prompt
5. [ ] Create `/api/v1/recipes/parse/image` endpoint
6. [ ] Add image preprocessing (rotation detection, contrast optimization)
7. [ ] Update documentation

**API Endpoints:**
- `POST /api/v1/recipes/parse/image` - Extract recipe from image upload

**Frontend:**
- [ ] Create `src/routes/recipes/add-from-image.tsx`
- [ ] Add image upload + camera capture option
- [ ] Show OCR preview before extraction
- [ ] Allow manual corrections

---

### Phase 6: Ingredient Normalization & User Preferences (Week 7)

**Goals:**
- Build normalized ingredient database
- Track user dietary restrictions & allergies
- Link ingredients to recipes

**Tasks:**
1. [ ] Create Alembic migration: `user_preferences` fields
2. [ ] Create Alembic migration: `ingredient` & `recipe_ingredient` tables
3. [ ] Build ingredient normalization service (map "1 tbsp olive oil" → 15ml olive oil)
4. [ ] Create `/api/v1/ingredients` endpoints (search, suggest)
5. [ ] Add user preferences endpoints: `/api/v1/users/preferences`
6. [ ] Create ingredient suggestion logic (autocomplete)
7. [ ] Update documentation: `docs/INGREDIENTS.md`

**API Endpoints:**
- `GET /api/v1/ingredients` - Search ingredient database
- `POST /api/v1/ingredients/suggest` - Get suggestions for text
- `GET /api/v1/users/me/preferences` - Get user preferences
- `PUT /api/v1/users/me/preferences` - Update preferences

**Frontend:**
- [ ] Create `src/routes/_layout/settings.tsx` - User preferences page
- [ ] Multi-select components for: dietary restrictions, allergies, cuisines, cook time
- [ ] Create `src/components/IngredientSearch.tsx` - Autocomplete component

---

### Phase 7: Advanced Search & Filtering (Week 8)

**Goals:**
- Full-text search on recipe title, description, tags
- Filter by ingredients, dietary needs, cuisine, cook time
- Save search filters & recent searches

**Tasks:**
1. [ ] Implement PostgreSQL full-text search
2. [ ] Create `RecipeSearchService` with complex query building
3. [ ] Add `/api/v1/recipes/search` endpoint with advanced filters
4. [ ] Implement recipe recommendation logic (based on user history)
5. [ ] Create saved searches feature
6. [ ] Update documentation: `docs/SEARCH.md`

**API Endpoints:**
- `GET /api/v1/recipes/search` - Advanced search with filters
- `POST /api/v1/users/me/saved-searches` - Save search
- `GET /api/v1/users/me/saved-searches` - Get saved searches

**Frontend:**
- [ ] Enhance `src/routes/recipes.tsx` with advanced search UI
- [ ] Add filter sidebar with checkboxes/sliders
- [ ] Show search suggestions & recent searches
- [ ] Display "You might also like" recommendations

---

### Phase 8: Meal Planning Engine (Week 9-10)

**Goals:**
- Generate weekly meal plans using Mistral
- Consider user preferences & dietary restrictions
- Create shopping lists from meal plans

**Tasks:**
1. [ ] Create Alembic migrations: `meal_plan`, `meal_plan_item`, `shopping_list` tables
2. [ ] Create `MealPlanService` with Mistral integration
3. [ ] Implement meal plan generation logic (AI-powered)
4. [ ] Create `/api/v1/meal-plans` endpoints (CRUD)
5. [ ] Create `/api/v1/shopping-lists` endpoints
6. [ ] Add filtering logic (respects user preferences)
7. [ ] Implement shopping list generation from meal plans
8. [ ] Update documentation: `docs/MEAL_PLANNING.md`

**API Endpoints:**
- `POST /api/v1/meal-plans/generate` - Generate weekly plan with AI
- `POST /api/v1/meal-plans` - Create manual meal plan
- `GET /api/v1/meal-plans` - List meal plans
- `GET /api/v1/meal-plans/{plan_id}` - Get meal plan details
- `PUT /api/v1/meal-plans/{plan_id}` - Update meal plan
- `DELETE /api/v1/meal-plans/{plan_id}` - Delete meal plan
- `POST /api/v1/meal-plans/{plan_id}/shopping-list` - Generate shopping list
- `GET /api/v1/shopping-lists/{list_id}` - Get shopping list
- `PUT /api/v1/shopping-lists/{list_id}/items/{item_id}` - Check off item

**Frontend:**
- [ ] Create `src/routes/_layout/meal-plan.tsx` - Meal plan management
- [ ] Create `src/components/MealPlanGenerator.tsx` - AI generation form
- [ ] Create `src/components/WeeklyMealView.tsx` - Week view with meals
- [ ] Create `src/routes/_layout/shopping-list.tsx` - Shopping list page
- [ ] Implement checklist functionality with persistence
- [ ] Add export to CSV/PDF

**Meal Planning Prompt Example:**
```
Generate a 7-day meal plan considering:
- User: {user_name}
- Dietary restrictions: {dietary_restrictions}
- Allergies: {allergies}
- Preferred cuisines: {cuisines}
- Max cook time: {max_cook_time}
- Available recipes: {recipe_list}

Return JSON with structure:
{
  "meals": [
    {
      "day": "Monday",
      "breakfast": {"recipe_id": "...", "recipe_title": "..."},
      "lunch": {...},
      "dinner": {...}
    },
    ...
  ],
  "notes": "..."
}
```

---

### Phase 9: UI/UX Polish & Modern Design (Week 11)

**Goals:**
- Implement sleek, modern UI design
- Ensure responsive design across devices
- Add animations & transitions

**Tasks:**
1. [ ] Audit all pages for modern design standards
2. [ ] Create consistent design system (colors, typography, spacing)
3. [ ] Implement smooth page transitions
4. [ ] Add loading skeletons for async data
5. [ ] Implement error boundaries with helpful messages
6. [ ] Add success/confirmation modals
7. [ ] Optimize images & assets
8. [ ] Create design documentation: `docs/UI_DESIGN.md`

**UI Enhancements:**
- [ ] Gradient backgrounds & glassmorphism effects
- [ ] Smooth hover states & micro-interactions
- [ ] Dark mode support (already in shadcn/ui)
- [ ] Responsive layout for mobile/tablet/desktop
- [ ] Accessibility improvements (ARIA labels, keyboard nav)

**Frontend Pages to Polish:**
- Recipe list & detail views
- Recipe add/edit forms
- Meal plan generator & viewer
- Shopping list with checklist
- User settings & preferences
- Dashboard/home page (overview of recent recipes, upcoming meals)

---

### Phase 10: Testing & Documentation (Week 12)

**Goals:**
- Comprehensive test coverage
- Complete documentation
- Ready for production

**Tasks:**
1. [ ] Write backend tests for recipe extraction (all parsers)
2. [ ] Write tests for meal planning service
3. [ ] Write E2E tests for key user flows (Playwright)
4. [ ] Create comprehensive API documentation
5. [ ] Create user guide: `docs/USER_GUIDE.md`
6. [ ] Create developer guide: `docs/DEVELOPER_GUIDE.md`
7. [ ] Performance testing & optimization
8. [ ] Security audit & hardening

**Testing Coverage:**
- [ ] Unit tests for extractors (50+ tests)
- [ ] Integration tests for API endpoints
- [ ] E2E tests for: recipe creation, meal plan generation, shopping list export
- [ ] Performance tests (large recipe database queries)

---

## API Endpoints

### Authentication (Existing)
```
POST   /api/v1/login                   - User login
POST   /api/v1/signup                  - User registration
POST   /api/v1/password-recovery       - Request password reset
POST   /api/v1/reset-password          - Reset password with token
```

### Recipes
```
GET    /api/v1/recipes                 - List recipes (paginated, filtered)
POST   /api/v1/recipes                 - Create recipe manually
GET    /api/v1/recipes/{recipe_id}     - Get recipe details
PUT    /api/v1/recipes/{recipe_id}     - Update recipe
DELETE /api/v1/recipes/{recipe_id}     - Delete recipe
GET    /api/v1/recipes/search          - Advanced search with filters

POST   /api/v1/recipes/parse/text      - Extract from plain text
POST   /api/v1/recipes/parse/url       - Extract from URL
POST   /api/v1/recipes/parse/youtube   - Extract from YouTube
POST   /api/v1/recipes/parse/image     - Extract from image (OCR)
```

### Ingredients
```
GET    /api/v1/ingredients             - Search ingredient database
GET    /api/v1/ingredients/{id}        - Get ingredient details
POST   /api/v1/ingredients/suggest     - Suggest ingredients for input text
```

### Meal Plans
```
POST   /api/v1/meal-plans              - Create meal plan
GET    /api/v1/meal-plans              - List user's meal plans
GET    /api/v1/meal-plans/{plan_id}    - Get meal plan details
PUT    /api/v1/meal-plans/{plan_id}    - Update meal plan
DELETE /api/v1/meal-plans/{plan_id}    - Delete meal plan
POST   /api/v1/meal-plans/generate     - Generate AI-powered meal plan
POST   /api/v1/meal-plans/{plan_id}/shopping-list - Generate shopping list
```

### Shopping Lists
```
GET    /api/v1/shopping-lists          - List shopping lists
GET    /api/v1/shopping-lists/{id}     - Get shopping list details
PUT    /api/v1/shopping-lists/{id}/items/{item_id} - Check off item
DELETE /api/v1/shopping-lists/{id}     - Delete shopping list
POST   /api/v1/shopping-lists/{id}/export - Export to CSV/PDF
```

### User Preferences
```
GET    /api/v1/users/me/preferences    - Get user preferences
PUT    /api/v1/users/me/preferences    - Update preferences
```

### Admin (Superuser only)
```
GET    /api/v1/admin/extraction-methods - List available extraction methods
POST   /api/v1/admin/settings          - Update system settings
```

---

## Frontend Components & Pages

### Page Structure

```
src/routes/
├── __root.tsx                    - Root layout with global providers
├── _layout.tsx                   - Protected route layout (sidebar, header)
├── login.tsx                     - Login page
├── signup.tsx                    - Sign up page
├── recover-password.tsx          - Password recovery
├── reset-password.tsx            - Password reset
└── _layout/
    ├── index.tsx                 - Dashboard/Home
    ├── recipes.tsx               - Recipe listing & search
    ├── recipes.add.tsx           - Add recipe (choose method)
    ├── recipes.add-manual.tsx    - Manual recipe entry
    ├── recipes.add-text.tsx      - Extract from text
    ├── recipes.add-url.tsx       - Extract from URL
    ├── recipes.add-youtube.tsx   - Extract from YouTube
    ├── recipes.add-image.tsx     - Extract from image
    ├── recipes.$id.tsx           - Recipe detail view
    ├── recipes.$id.edit.tsx      - Edit recipe
    ├── meal-plan.tsx             - Meal plan management
    ├── meal-plan.generate.tsx    - AI meal plan generator
    ├── shopping-list.tsx         - Shopping list viewer
    ├── settings.tsx              - User preferences/settings
    └── admin.tsx                 - Admin panel (system settings)
```

### Key Components

#### Recipe Components
```
src/components/
├── Recipes/
│   ├── RecipeCard.tsx            - Display recipe summary (card)
│   ├── RecipeDetail.tsx          - Full recipe view
│   ├── RecipeForm.tsx            - Form for manual entry
│   ├── RecipeSearch.tsx          - Search & filter UI
│   ├── RecipeFilter.tsx          - Advanced filter sidebar
│   ├── ExtractorSelector.tsx     - Choose extraction method
│   └── RecipePreview.tsx         - Preview before saving
```

#### Extraction Components
```
├── Extraction/
│   ├── TextInput.tsx             - Plain text input form
│   ├── UrlInput.tsx              - URL input with preview
│   ├── YoutubeInput.tsx          - YouTube URL input
│   ├── ImageUpload.tsx           - Image upload & preview
│   ├── ExtractionProgress.tsx    - Loading & progress indicator
│   └── ExtractionResult.tsx      - Show extracted data
```

#### Meal Planning Components
```
├── MealPlanning/
│   ├── MealPlanForm.tsx          - Form to trigger AI generation
│   ├── WeeklyMealView.tsx        - 7-day meal display
│   ├── MealPlanCard.tsx          - Summary card
│   ├── MealSwapper.tsx           - Replace meal recipe
│   └── MealPlanPreview.tsx       - Before saving
```

#### Shopping List Components
```
├── ShoppingList/
│   ├── ShoppingListView.tsx      - Main list display
│   ├── ShoppingListItem.tsx      - Individual item with checkbox
│   ├── ShoppingListExport.tsx    - Export options (CSV/PDF)
│   ├── CategoryGrouped.tsx       - Group items by category
│   └── ShoppingListShare.tsx     - Share list (future)
```

#### Common Components
```
├── Common/
│   ├── LoadingSkeleton.tsx       - Generic loading state
│   ├── ErrorBoundary.tsx         - Error handling
│   ├── ConfirmDialog.tsx         - Delete confirmation
│   ├── SuccessToast.tsx          - Notification
│   ├── SearchBar.tsx             - Reusable search input
│   ├── PaginationControls.tsx    - Page navigation
│   └── EmptyState.tsx            - No data display
```

### Custom Hooks

```
src/hooks/
├── useRecipes.ts                 - Fetch & manage recipes
├── useMealPlans.ts               - Fetch & manage meal plans
├── useShoppingLists.ts           - Fetch & manage shopping lists
├── useRecipeExtraction.ts        - Handle extraction flow
├── useUserPreferences.ts         - Get/update user preferences
├── useSearch.ts                  - Advanced search state
└── useMealPlanGeneration.ts      - AI meal plan generation
```

---

## UI/UX Design Principles

### Modern Design System

#### Color Palette
- **Primary**: Modern slate/navy (not pure black)
- **Accent**: Vibrant teal/emerald (for CTAs)
- **Success**: Clean green
- **Error**: Soft red
- **Background**: Off-white with subtle gradients
- **Dark Mode**: Dark slate with high contrast accents

#### Typography
- **Headlines**: Geometric, modern sans-serif (Inter, SF Pro)
- **Body**: Readable sans-serif with good line height
- **Code**: Monospace for ingredient quantities, times

#### Spacing & Layout
- Generous whitespace (at least 16px gutters)
- 12-column grid for consistency
- Mobile-first responsive design

#### Components
- Rounded corners (8-16px radius) for modern feel
- Smooth shadows (not harsh drop shadows)
- Glassmorphism effects for overlays/cards
- Micro-animations on interactions (fade, slide, scale)

#### Key Pages Design

**Home/Dashboard**
- Hero section with platform description
- Quick actions: "Add Recipe", "Generate Meal Plan"
- Recent recipes grid
- Upcoming meals preview
- Stats dashboard (total recipes, favorite cuisines)

**Recipe Browser**
- Large, clickable recipe cards with images
- Hover effects reveal quick actions
- Filter/search sidebar (collapsible on mobile)
- Infinite scroll or pagination
- Favorites/bookmarks system

**Recipe Detail**
- High-quality recipe image/video
- Ingredient list with checkboxes
- Step-by-step instructions
- Nutrition info (if available)
- Action buttons: Add to meal plan, Share, Edit, Delete

**Recipe Addition**
- Method selector: Cards for each extraction method
- Intuitive forms for each input type
- Real-time preview as user types
- Manual editing capability before save

**Meal Plan View**
- Calendar-like 7-day grid
- Each day shows breakfast, lunch, dinner
- Click to swap recipes
- Color coding by meal type
- "Generate another" button to re-roll options

**Shopping List**
- Organized by category (Produce, Dairy, Meat, Pantry)
- Checkboxes with smooth animations
- Estimated cost (if possible)
- Export options (CSV, PDF)
- Share/print button

---

## Mistral Integration Strategy

### API Setup

```python
# backend/app/core/mistral_client.py
from mistralai.client import MistralClient

class MistralIntegrationService:
    def __init__(self, api_key: str):
        self.client = MistralClient(api_key=api_key)
        self.model = "mistral-large"  # or "mistral-medium" for cost-saving
    
    async def extract_recipe_from_text(self, text: str) -> dict:
        """Parse recipe from plain text"""
        ...
    
    async def extract_recipe_from_html(self, html: str, url: str) -> dict:
        """Parse recipe from website HTML"""
        ...
    
    async def extract_recipe_from_image(self, image_b64: str) -> dict:
        """Extract recipe from image OCR"""
        ...
    
    async def normalize_ingredient(self, ingredient_text: str) -> dict:
        """Normalize ingredient string to standard format"""
        ...
    
    async def generate_meal_plan(self, preferences: dict, recipes: list) -> dict:
        """Generate weekly meal plan from preferences"""
        ...
    
    async def generate_shopping_list(self, meal_plan: dict) -> list:
        """Generate shopping list from meal plan"""
        ...
```

### Rate Limiting & Cost Control

- Cache extraction results (avoid re-parsing same URL)
- Implement request rate limiting (e.g., 100 requests/hour per user)
- Use cheaper model variant for simple tasks
- Implement exponential backoff for API failures
- Monitor API costs & quota

### Prompt Engineering Strategy

**Recipe Extraction Prompts:**
- Structured output (JSON format)
- Clear field definitions & validation rules
- Examples for edge cases
- Instructions for missing data handling

**Meal Planning Prompts:**
- User context (preferences, restrictions, available recipes)
- Variety requirements (avoid same cuisine every day)
- Difficulty balancing (mix easy & complex recipes)
- Cost optimization hints

### Error Handling

```python
class RecipeExtractionError(Exception):
    """Raised when extraction fails"""
    pass

class MistralApiError(Exception):
    """Raised when Mistral API call fails"""
    pass

# Retry logic
async def call_mistral_with_retry(func, max_retries=3):
    for attempt in range(max_retries):
        try:
            return await func()
        except MistralApiError:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(2 ** attempt)  # exponential backoff
```

---

## Infrastructure Changes

### Traefik → Caddy Migration

**File changes:**

1. **Remove** `compose.traefik.yml`
2. **Update** `compose.yml` and `compose.override.yml` with Caddy config

**Caddy Benefits:**
- Simpler configuration (single Caddyfile vs Traefik YAML)
- Automatic HTTPS with Let's Encrypt
- Built-in JSON/DNS APIs
- Lower memory footprint
- Better performance for simple deployments

**Caddyfile Structure:**
```
# Production setup (compose.yml)
{$DOMAIN}:443 {
    reverse_proxy backend:8000
    encode gzip
}

frontend.{$DOMAIN}:443 {
    reverse_proxy frontend:80
    file_server
}

api.{$DOMAIN}:443 {
    reverse_proxy backend:8000
}

# Development setup (compose.override.yml)
localhost:80 {
    reverse_proxy backend:8000
}

localhost:3000 {
    reverse_proxy frontend:5173
}
```

---

## Testing Strategy

### Backend Testing

**Unit Tests** (pytest):
- Recipe extraction with mocked Mistral responses
- Ingredient normalization logic
- Meal plan generation algorithm
- Search & filter logic
- Error handling

**Integration Tests:**
- Full API endpoint tests
- Database transactions
- End-to-end extraction → storage
- Meal plan generation → shopping list generation

**Test Data:**
- Fixtures for various recipe formats
- Mock Mistral responses
- Sample images & URLs

### Frontend Testing

**Component Tests** (Vitest):
- RecipeCard rendering
- Filter UI interactions
- Form submissions
- Error states

**E2E Tests** (Playwright):
- User flow: Browse recipes → Add new recipe → Generate meal plan → Create shopping list
- Extract recipe from text
- Extract recipe from URL
- Generate meal plan with preferences
- Export shopping list

**Performance Tests:**
- Large recipe list rendering (1000+ items)
- Search performance
- Image upload handling

---

## Progress Tracking

### Status Legend
- 🟢 Completed
- 🟡 In Progress
- 🔴 Not Started
- ⏸️ Blocked

### Phase Completion Checklist

#### Phase 1: Foundation & Infrastructure
- [ ] 🔴 Caddy migration
- [x] 🟢 Recipe models (SQLModel) — `feat/init-recipe-model` branch
- [x] 🟢 Alembic migrations — `d835bb4c7d6f` revision
- [x] 🟢 Recipe CRUD API — 12 CRUD + 12 API integration tests
- [ ] 🔴 Recipe search endpoint
- [ ] 🔴 TypeScript client generation
- [ ] 🔴 Frontend recipe pages
- [x] 🟢 Documentation (Architecture, Recipe Model)
- [x] 🟢 Mistral client scaffold — Phase 2+ methods stubbed

#### Phase 2: Text Parser
- [x] 🟢 TextRecipeExtractor class
- [x] 🟢 Mistral integration
- [x] 🟢 ExtractionCache model
- [x] 🟢 Parse/text endpoint
- [x] 🟢 Validation & error handling
- [ ] 🔴 Frontend text extraction UI
- [ ] 🔴 Documentation (Recipe Extraction)

#### Phase 3: URL Parser
- [ ] 🔴 UrlRecipeExtractor class
- [ ] 🔴 JSON-LD detection
- [ ] 🔴 HTML parsing
- [ ] 🔴 Parse/url endpoint
- [ ] 🔴 Frontend URL extraction UI
- [ ] 🔴 Error handling for network issues

#### Phase 4: YouTube Parser
- [ ] 🔴 YoutubeRecipeExtractor class
- [ ] 🔴 YouTube API integration
- [ ] 🔴 Caption extraction
- [ ] 🔴 Parse/youtube endpoint
- [ ] 🔴 Frontend YouTube extraction UI

#### Phase 5: Image OCR Parser
- [ ] 🔴 ImageRecipeExtractor class
- [ ] 🔴 Mistral Vision API integration
- [ ] 🔴 Image preprocessing
- [ ] 🔴 Parse/image endpoint
- [ ] 🔴 Frontend image upload UI

#### Phase 6: Ingredients & Preferences
- [ ] 🔴 Ingredient normalization service
- [ ] 🔴 Ingredient database
- [ ] 🔴 User preferences model
- [ ] 🔴 Ingredient endpoints
- [ ] 🔴 Frontend settings page
- [ ] 🔴 Documentation (Ingredients)

#### Phase 7: Advanced Search
- [ ] 🔴 Full-text search implementation
- [ ] 🔴 RecipeSearchService
- [ ] 🔴 Search/filter endpoints
- [ ] 🔴 Frontend search UI with advanced filters
- [ ] 🔴 Saved searches feature
- [ ] 🔴 Documentation (Search)

#### Phase 8: Meal Planning
- [ ] 🔴 Alembic migrations (meal_plan, shopping_list)
- [ ] 🔴 MealPlanService
- [ ] 🔴 AI meal plan generation
- [ ] 🔴 Shopping list generation
- [ ] 🔴 Meal plan endpoints
- [ ] 🔴 Shopping list endpoints
- [ ] 🔴 Frontend meal plan UI
- [ ] 🔴 Frontend shopping list UI
- [ ] 🔴 Export functionality (CSV/PDF)
- [ ] 🔴 Documentation (Meal Planning)

#### Phase 9: UI/UX Polish
- [ ] 🔴 Design system documentation
- [ ] 🔴 Modern styling across pages
- [ ] 🔴 Responsive design
- [ ] 🔴 Animations & transitions
- [ ] 🔴 Loading states & skeletons
- [ ] 🔴 Error handling UI
- [ ] 🔴 Accessibility improvements
- [ ] 🔴 Documentation (UI Design)

#### Phase 10: Testing & Documentation
- [ ] 🔴 Backend test suite
- [ ] 🔴 Frontend test suite
- [ ] 🔴 E2E tests
- [ ] 🔴 API documentation
- [ ] 🔴 User guide
- [ ] 🔴 Developer guide
- [ ] 🔴 Performance optimization

---

## Document Structure

### Main Documentation Files

```
docs/
├── ROADMAP.md                 - This file (project planning & progress)
├── ARCHITECTURE.md            - High-level architecture & design decisions
├── RECIPE_MODEL.md            - Detailed recipe data model & schema
├── RECIPE_EXTRACTION.md       - Recipe parsing methods & Mistral integration
├── INGREDIENTS.md             - Ingredient normalization & database
├── MEAL_PLANNING.md           - Meal plan generation algorithm
├── SEARCH.md                  - Search & filtering implementation
├── UI_DESIGN.md               - UI/UX design system & component guide
├── API_GUIDE.md               - OpenAPI documentation & endpoints
├── USER_GUIDE.md              - End-user documentation (feature tutorials)
├── DEVELOPER_GUIDE.md         - Developer setup, environment, testing
├── MISTRAL_INTEGRATION.md     - Mistral API setup & prompt engineering
├── DATABASE_SETUP.md          - PostgreSQL & Alembic migration guide
└── DEPLOYMENT.md              - Production deployment & infrastructure
```

### How to Use This Roadmap

1. **For Planning:** Refer to "Implementation Phases" for what to build next
2. **For Tracking:** Update "Progress Tracking" checklist as tasks complete
3. **For Context:** Link from code to relevant documentation
4. **For AI Assistance:** Reference phase descriptions when asking for code help

---

## Quick Reference: Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| **LLM Provider** | Mistral | Open-source-friendly, good pricing, vision API for OCR |
| **Recipe Parsing** | Incremental rollout | Start simple (text), add complexity (video, OCR) |
| **UI Framework** | shadcn/ui + Tailwind | Modern, accessible, highly customizable |
| **Reverse Proxy** | Caddy | Simple config, auto HTTPS, lower overhead than Traefik |
| **Database** | PostgreSQL | Proven, full-text search, JSON support |
| **API Docs** | FastAPI OpenAPI + TypeScript client generation | Type safety, auto-sync between backend & frontend |
| **Ingredient DB** | Dynamic normalization via LLM | Flexible for user recipes, avoids manual curation |
| **Caching** | Result caching in DB | Avoid re-parsing same content, reduce Mistral calls |

---

## Next Steps

1. **Week 1:** Complete Phase 1 tasks (Caddy setup, basic recipe CRUD)
2. **Week 2-3:** Build text extraction (Phase 2)
3. **Continue:** Add URL, YouTube, and image extraction methods incrementally
4. **Week 7+:** Add advanced features (meal planning, shopping lists)
5. **Week 11+:** Polish UI/UX and comprehensive testing

---

**Last Updated:** 2026-02-15  
**Next Review:** After Phase 1 completion
