# Shyft Studio — AI Website Builder

Shyft Studio is an AI-powered website builder built for non-technical, traditional business owners. Instead of asking users to write prompts or manage layout builders, Shyft Studio conducts a guided conversational interview, extracts structured business knowledge, plans the website architecture, generates tailored content and design configurations, and renders a responsive, editable, and publishable website.

---

## 1. Project Overview

**Core Product Flow:**
1. Ask business owners simple conversational questions.
2. Understand their business, customers, services, and brand identity.
3. Generate a structured website plan.
4. Generate website content and design configurations.
5. Render a responsive website.
6. Allow editing, previewing, and publishing.

> **Current Phase:** Phase 1 — Project Foundation. All architectural scaffolding, routing, API setup, health checks, MongoDB connection management, and environment configuration are in place. AI discovery and website generation features will be implemented in subsequent phases.

---

## 2. Technology Stack

### Frontend
- **React 19** + **Vite** (JavaScript)
- **Tailwind CSS v4** (`@tailwindcss/vite`)
- **shadcn/ui** component foundation (`class-variance-authority`, `clsx`, `tailwind-merge`, `@radix-ui/react-slot`)
- **React Router** (`react-router-dom`)
- **Axios** for backend API communication
- **Lucide React** icons

### Backend
- **FastAPI** (Python 3.11+)
- **Uvicorn** ASGI server
- **Pydantic** & **pydantic-settings** for request/response validation and environment settings
- **PyMongo (`AsyncMongoClient`)** + **dnspython** + **certifi** for async MongoDB Atlas connectivity
- **python-dotenv** for local environment loading
- **Google Gen AI SDK (`google-genai`)** installed and ready for upcoming Gemini AI phases

### Database
- **MongoDB Atlas**
- Planned collections: `businesses`, `conversations`, `websites`, `published_sites`

---

## 3. Architecture Overview

The repository uses a clean, independently runnable frontend and backend separation:

```text
Shyft-Ai-studio/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Versioned REST API routers and endpoints
│   │   ├── core/            # Settings, logging, centralized error handling
│   │   ├── database/        # Async MongoDB connection manager
│   │   ├── models/          # Domain models (upcoming phases)
│   │   ├── prompts/         # Gemini prompt builders (upcoming phases)
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── services/        # Business & health-check services
│   │   ├── utils/           # Shared backend utilities
│   │   └── main.py          # FastAPI entry point & lifespan hooks
│   ├── seed/                # Seed scripts (upcoming phases)
│   ├── tests/               # Backend test suite
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── assets/          # Static assets
│   │   ├── components/
│   │   │   ├── common/      # Reusable UI building blocks
│   │   │   ├── layout/      # Navbar, Sidebar, Footer
│   │   │   └── ui/          # shadcn/ui primitives
│   │   ├── context/         # React Context providers
│   │   ├── hooks/           # Custom React hooks
│   │   ├── layouts/         # Application and public site shells
│   │   ├── pages/           # Route views
│   │   ├── services/        # Axios client & API modules
│   │   ├── utils/           # Utility helpers and route config
│   │   ├── App.jsx          # Router configuration
│   │   ├── index.css        # Tailwind v4 & theme CSS variables
│   │   └── main.jsx         # React mount entry point
│   ├── .env.example
│   ├── components.json
│   ├── jsconfig.json
│   ├── package.json
│   └── vite.config.js
├── .gitignore
└── README.md
```

### API Endpoints
- `GET /api/v1/health` — Returns API liveness status independent of database connectivity.
- `GET /api/v1/health/database` — Pings MongoDB Atlas and returns `200 OK` when connected or `503 Service Unavailable` when unconfigured/disconnected.
- `POST /api/v1/businesses` — Validates and persists business onboarding details into MongoDB (`businesses` collection).
- `GET /api/v1/businesses/{business_id}` — Retrieves an onboarded business profile by `business_id`.
- `POST /api/v1/discovery/start` — Creates or resumes an adaptive discovery conversation for a business.
- `POST /api/v1/discovery/answer` — Persists an owner's answer and generates the next contextual question or completes discovery.
- `GET /api/v1/discovery/{conversation_id}` — Retrieves conversation messages, collected information, status, and progress.
- `GET /api/v1/discovery/{conversation_id}/progress` — Retrieves discovery completion progress and missing mandatory topics.
- `POST /api/v1/profiles/extract/{business_id}` — Extracts, normalizes, validates, and versions a structured business profile from onboarding + discovery records.
- `GET /api/v1/profiles/{business_id}` — Retrieves the latest (or specific `?version=N`) extracted business profile.
- `PATCH /api/v1/profiles/{business_id}` — Saves owner edits, resolves flagged conflicts, or confirms profile readiness as a new version.
- `GET /api/v1/profiles/{business_id}/completeness` — Returns category-specific completeness percentage, missing fields, conflicts, and generation readiness.
- `POST /api/v1/websites/generate` — Validates finalized profile readiness and generates a versioned website specification draft.
- `GET /api/v1/websites/{website_id}` — Retrieves the latest (or specific `?version=N`) website specification.
- `GET /api/v1/websites/{website_id}/editor` — Loads website draft, version history, and approved section/theme registry options for the visual editor.
- `PATCH /api/v1/websites/{website_id}` — Saves visual editor changes (`expected_version` optimistic concurrency) as a new draft version.
- `GET /api/v1/websites/{website_id}/versions` — Lists saved versions and change summaries for a website.
- `POST /api/v1/websites/{website_id}/versions/{version_id}/restore` — Restores an earlier version non-destructively as a new current version.
- `POST /api/v1/assets/upload` — Validates and uploads PNG, JPG, or WEBP image assets (up to 5 MB).
- `GET /api/v1/assets/{asset_id}` — Serves an uploaded verified image asset.
- `GET /api/v1/websites/business/{business_id}` — Lists latest draft and saved website versions for a business.
- `POST /api/v1/websites/{website_id}/regenerate` — Regenerates a website specification using the latest approved profile while preserving prior versions.

### Frontend Routes
- `/` — Public landing page (`HomePage`)
- `/onboarding` — 5-step guided business onboarding wizard
- `/discovery` — Conversational AI discovery interface (`?business_id=...`)
- `/business-profile/:businessId` — Structured business profile review, conflict resolution & editing
- `/website-generation/:businessId` — Website generation trigger, readiness check, and theme selection
- `/website-draft/:websiteId` — Generated website draft summary (pages, sections, navigation, theme preview)
- `/website-preview/:websiteId` — Interactive live website preview with Desktop / Tablet / Mobile viewports
- `/website-editor/:websiteId` — Three-panel visual website editor with inline editing, section & page management, theme editor, image uploads, undo/redo, auto-save, and version history
- `/site-preview/:websiteId` — Full-screen standalone preview tab
- `/dashboard` — Business dashboard placeholder
- `/editor/:websiteId` — Website editor & preview placeholder
- `/site/:slug` — Published public website shell placeholder

---

## 4. Prerequisites

- **Node.js** 18+ (verified with v24.19.0) and **npm** 9+
- **Python** 3.11+
- **MongoDB Atlas** cluster URI (or local MongoDB instance) for database connectivity

---

## 5. Local Setup Instructions

### Backend Setup
```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

Install Python dependencies:
```bash
pip install -r requirements.txt
```

### Frontend Setup
```bash
cd frontend
npm install
```

---

## 6. Environment Variable Instructions

Never commit `.env` files or API keys to Git. Copy the example files and fill in your credentials:

### Backend (`backend/.env`)
```bash
cp backend/.env.example backend/.env
```
Variables in `backend/.env`:
- `MONGODB_URI` — MongoDB Atlas connection string (e.g. `mongodb+srv://user:pass@cluster.mongodb.net/?retryWrites=true&w=majority`)
- `DATABASE_NAME` — Target database name (default: `shyft_studio`)
- `GEMINI_API_KEY` — Google Gemini API key (used in later phases)
- `FRONTEND_URL` — Allowed frontend origin for CORS (default: `http://localhost:5173`)
- `ENVIRONMENT` — Runtime environment (`development` or `production`)
- `LOG_LEVEL` — Logging level (`INFO`, `DEBUG`, `WARNING`)

### Frontend (`frontend/.env`)
```bash
cp frontend/.env.example frontend/.env
```
Variables in `frontend/.env`:
- `VITE_API_BASE_URL` — Backend API base URL (default: `http://localhost:8000/api/v1`)

---

## 7. How to Start the Frontend

From the `frontend/` directory:
```bash
npm run dev
```
The frontend runs at `http://localhost:5173`.

To build for production:
```bash
npm run build
```

---

## 8. How to Start the Backend

From the `backend/` directory (with the virtual environment activated):
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
The backend runs at `http://localhost:8000`. Interactive OpenAPI docs are available at `http://localhost:8000/docs`.

---

## 9. Current Implementation Status

- [x] **Phase 1: Project Foundation**
  - React + Vite + Tailwind CSS + shadcn/ui + React Router + Axios + Lucide Icons
  - Responsive application shell and placeholder routes (`/`, `/onboarding`, `/discovery`, `/dashboard`, `/editor/:websiteId`, `/site/:slug`)
  - FastAPI application with `/api/v1` versioning, CORS, structured logging, centralized exception handling
  - Async MongoDB connection manager (`PyMongo AsyncMongoClient`) and separate API/DB health endpoints
  - Environment configuration and documentation
- [x] **Phase 2: Frontend UI & Business Onboarding**
  - Warm minimalist SaaS design system (`DM Sans` + `Fraunces`, ivory/charcoal/forest-sage palette)
  - Public landing page at `/` (navbar, hero, example website showcase, how it works, benefits, final CTA, footer)
  - Reusable application layout (`AppLayout`, `PageContainer`, loading/error states)
  - 5-step business onboarding wizard (`/onboarding`) with visual category cards, validation, backward edit preservation, and API error handling
  - Backend `POST /api/v1/businesses` and `GET /api/v1/businesses/{business_id}` with MongoDB persistence and `/discovery?business_id=...` handoff
- [x] **Phase 3: AI-Powered Adaptive Discovery Engine**
  - Category-specific configurable discovery plans (Restaurant/Cafe, Salon/Beauty, Healthcare/Clinic, Retail/Shop, Consultancy/Agency, Education/Coaching, Other)
  - Gemini structured JSON question generation via `google-genai` (`GeminiService`) with bounded retries, timeouts, topic validation, and deterministic fallback questions
  - Discovery context, answer processing (including contextual follow-ups), progress tracking, and deterministic completion manager
  - MongoDB `conversations` collection persistence with unique `business_id` session constraint and atomic answer writes before AI generation
  - Full conversational UI at `/discovery` with progress bar, completed topic pills, suggested answer chips, AI thinking indicator, error retry, refresh-safe session resume, and completion screen
- [x] **Phase 4: AI Business Profile Extraction & Intelligence Engine**
  - Provenance-tracked `BusinessProfileData` Pydantic schemas across 10 logical sections + industry-specific structures
  - Deterministic merger, normalizer, factual validator (zero hallucinated contact/pricing/hours/offerings), and conflict detector
  - Category-aware completeness and website-generation readiness engine
  - Gemini structured extraction (`GeminiProfileExtraction`) with bounded retries and deterministic fallback
  - Versioned MongoDB persistence (`business_profiles` collection) and `/api/v1/profiles/*` endpoints
  - Interactive Business Profile Review UI at `/business-profile/:businessId` with conflict resolution, section editing, refresh, and confirmation
- [x] **Phase 5: AI Website Generation Engine**
  - Controlled Pydantic website specification schemas (`WebsiteResponse`, `WebsitePage`, `WebsiteSection`, `ThemeConfig`, `NavigationConfig`, 17 approved `SectionType` values, 6 curated `ThemePreset` palettes)
  - Modular generation pipeline (`ThemeGenerator`, `WebsitePlanner`, `WebsiteContentGenerator`, `WebsiteValidator`, `WebsitePersistenceService`, `WebsiteGeneratorService`)
  - Strict factual safety & anti-hallucination validation (blocks invented contact info, prices, hours, testimonials, reviews, awards, fake team data, and executable HTML/JS)
  - Versioned MongoDB persistence (`websites` collection) with idempotent `/generate` and non-destructive `/regenerate`
  - Frontend generation flow (`/website-generation/:businessId`) and draft summary view (`/website-draft/:websiteId`)
- [x] **Phase 6: Dynamic Website Renderer & Live Preview**
  - Controlled `SECTION_REGISTRY` mapping all 17 approved section types (`hero` through `footer`) to dynamic React components
  - Centralized `ThemeProvider` and sanitization utilities (`themeUtils.js`) mapping `ThemeConfig` tokens to scoped CSS variables
  - Dynamic `WebsiteRenderer`, `WebsitePageRenderer`, `SectionRenderer`, `WebsiteHeader`, `WebsiteNavigation`, and `WebsiteFooter` supporting single/multi-page sites and container-responsive layouts
  - Live preview studio at `/website-preview/:websiteId` with Desktop (1280px), Tablet (768px), and Mobile (390px) viewports plus new-tab standalone preview (`/site-preview/:websiteId`)
- [x] **Phase 7: Visual Website Editor**
  - Three-panel responsive editor (`/website-editor/:websiteId`) reusing the Phase 6 renderer with inline text editing, section selection, and live viewport switching
  - Section management (add from approved registry, drag-and-drop + keyboard reorder, duplicate, hide/show, delete with confirmation)
  - Centralized Theme Editor (presets, color pickers, fonts, spacing, radius, button/card styles, reset to generated theme)
  - Page management (add/delete pages, edit titles/labels/slugs/SEO with navigation integrity)
  - Verified image upload & management (`POST /api/v1/assets/upload`, PNG/JPG/WEBP magic-byte check, 5 MB limit)
  - Coalesced Undo/Redo (`Ctrl+Z` / `Ctrl+Shift+Z`), debounced auto-save, optimistic concurrency (`409 VERSION_CONFLICT`), unsaved-changes guard, and non-destructive Version History restore
- [x] **Phase 8: Website Publishing Engine & Business Dashboard**
  - Publication lifecycle separating `draft`, `published`, `unpublished`, and `archived` states across `website_publications` and immutable `published_sites` snapshots
  - Slug normalization, reserved-word protection, custom slug availability checks, and unique collision-free defaults (`/site/:slug`)
  - Publishing & dashboard APIs (`POST /api/v1/websites/{website_id}/publish`, `GET /publish-status`, `POST /unpublish`, `POST /archive`, `POST /unarchive`, `POST /slug`, `GET /websites/dashboard`, `GET /businesses/{business_id}/websites`, and strictly public `GET /api/v1/public/sites/{slug}`)
  - Business Dashboard (`/dashboard`) with overview metrics, business scope filter, preview thumbnails, quick actions, publish confirmation modal (including unsaved-changes guard), and Manage Settings modal
  - Public published website route (`/site/:slug`) reusing `WebsiteRenderer` with zero studio chrome, per-page dynamic SEO/Open Graph tags, and dedicated 404 experience
