---
name: maplead-development
description: Development workflow and architecture rules for building, testing, debugging and extending the MapLead AI business lead-generation platform.
---

# MapLead AI development guide

Shared hard rules are in `AGENTS.md`. This file holds the detail.

## Project purpose
Users search businesses by country, city and category, review results in a dashboard, save leads to the database, manage them (filter, sort, notes, status, duplicates), export to CSV/Excel, and later get AI lead scoring.

## Technology stack
- Frontend: React, Vite, JavaScript, Tailwind CSS v4, Axios, React Router, Lucide React
- Backend: Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic
- Database: SQLite (file `backend/maplead.db`) with Alembic migrations in `backend/alembic` (run `alembic upgrade head`). Alembic runs in batch mode for SQLite. Keep models portable (generic `JSON`, `UTCDateTime`) so another database remains possible.
- Data: Pandas, OpenPyXL
- AI: Groq API (OpenAI-compatible chat completions, JSON mode)

## Architecture
- `backend/app/api` routes, `core` config/logging, `database` engine/session, `models` SQLAlchemy models, `schemas` Pydantic schemas, `services` business logic (`providers`, `lead_management`, `export`), `main.py` app entry.
- `frontend/src` has `components`, `layouts`, `pages`, `services` (all API calls), `hooks`, `context`, `assets`.
- Data sources sit behind `BusinessDataProvider` (search, details, normalized records, errors, pagination/limits). Swapping a provider must not require app-wide rewrites.

## File organization
Keep modules small and single-purpose. Routes call services; services do the work; routes never hold business logic. Pages compose components; pages never call Axios directly.

## Coding conventions
- Python: type hints, small functions, no unused dependencies.
- React: function components, reusable UI pieces, consistent loading, error and empty states.
- Add a dependency only when clearly needed.

## API conventions
- REST under `/api`, Pydantic request/response models, correct status codes.
- Centralized error handling; never leak stack traces, credentials or connection strings in responses.
- Swagger docs at `/docs`.

## Database conventions
- SQLAlchemy 2 style, foreign keys, indexes on lookup columns, unique constraints where correct.
- UTC timestamps via the `UTCDateTime` type (SQLite drops time zones). SQLite needs `PRAGMA foreign_keys=ON` (set in `database/session.py`). Tables: users, searches, leads, lead_notes, exports. No extra tables without reason.
- Duplicates: match on stable provider IDs first; use careful rules for other sources. Similar names alone are not a match.

## Security requirements
- Secrets only in backend environment variables; `.env` is git-ignored; `.env.example` has placeholders only.
- API keys never reach the frontend. CORS limited to configured origins.
- Respect provider terms for storing and exporting data (including Google Places content).
- Auth: httpOnly cookie sessions (JWT, `SECRET_KEY`), scrypt password hashes, `token_version` to sign out all devices. Every route except health and auth requires `get_current_user`; every query is scoped by `user_id`. Same error message for every failed login.
- Rate limits (`core/rate_limit.py`): login, registration, password change, searches, AI analysis, exports.
- Website analysis fetches untrusted URLs. Never weaken `services/ai/web.py`: public hosts only, ports 80/443, redirects re-checked, size limit, robots.txt respected.
- AI output is untrusted and labeled: website text is fenced as data in the prompt, output is validated, and AI fields (`ai_*`) are always shown and exported as AI-generated, separate from verified data.

## UI design system
- Dark SaaS look. Background #0B1120, sidebar #111827, cards #172033, borders #263449, accent teal #14B8A6, text #F8FAFC, secondary text #94A3B8.
- Rounded cards, subtle borders, Lucide icons, restrained motion, responsive layouts, skeletons, empty states, error states, toasts.

## Testing workflow
- Backend: `pytest` from `backend/`. Frontend: `npm run build` (and tests once added).
- Test the happy path and the failure path (for example, database down).
- Verify frontend, backend and database independently, then together.

## Milestone process
1. Inspect the project. 2. State the objective. 3. List files to create or change. 4. Implement. 5. Explain key decisions. 6. Run tests. 7. Report errors and fixes. 8. Give a completion summary. 9. Wait for approval before the next milestone.
Milestones: 1 Foundation, 2 Dashboard UI, 3 Provider integration, 4 Lead management, 5 Exports, 6 AI intelligence, 7 Auth and security, 8 Testing and deployment.
