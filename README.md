# MapLead AI

Business lead-generation platform. Built so far: Milestones 1 to 7
(foundation, dashboard UI, data providers, lead management, exports, AI analysis, sign-in and security).

No database server is needed. Data is stored in one SQLite file: `backend/maplead.db`.

## 1. Install the tools (once)
- Python 3.11 or newer (python.org). Tick "Add python.exe to PATH" in the installer.
- Node.js 20 or newer (nodejs.org).
- Git (git-scm.com), optional.

## 2. Backend
Open a terminal in the `backend` folder:

    python -m venv .venv
    .venv\Scripts\Activate.ps1        (Windows PowerShell)   |   source .venv/bin/activate   (Mac/Linux)
    pip install -r requirements.txt
    copy .env.example .env            (Windows)   |   cp .env.example .env   (Mac/Linux)
    alembic upgrade head
    uvicorn app.main:app --reload --port 8000

`alembic upgrade head` creates `maplead.db` with all tables. API docs: http://localhost:8000/docs

If PowerShell blocks the activate script, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

Open `backend/.env` and set a secret used to sign logins (otherwise everyone is signed out on every restart):

    python -c "import secrets; print(secrets.token_urlsafe(48))"

Paste the result after `SECRET_KEY=`, then restart the backend.

## 3. Frontend (second terminal)
Open a terminal in the `frontend` folder:

    npm install
    copy .env.example .env            (Windows)   |   cp .env.example .env   (Mac/Linux)
    npm run dev

Open **http://localhost:5173** (use `localhost`, not `127.0.0.1`) and click "Create an account".

## 4. Optional keys (in backend/.env, then restart the backend)
- `OUTSCRAPER_API_KEY`: business search; results can be saved and exported. Check that your plan and terms allow your use.
- `GOOGLE_PLACES_API_KEY`: business search; results are view-only (Google's terms).
- `GROQ_API_KEY`: AI website analysis. If the model is rejected, set `GROQ_MODEL` to a current one from Groq's model list.
Keys stay on the backend. The Settings page shows what is ready.

After you create your own account, set `ALLOW_REGISTRATION=false` in `backend/.env` if nobody else should sign up.

## 5. Tests
    cd backend && pytest              (uses a temporary database, never your real data)
    cd frontend && npm test
    cd frontend && npm run build

## 6. Back up or reset your data
- Back up: stop the backend, copy `backend/maplead.db`.
- Reset: stop the backend, delete `backend/maplead.db` (and the `.db-wal` / `.db-shm` files), run `alembic upgrade head`.

## 7. Git
    git init
    git add .
    git commit -m "Milestones 1 to 7"
`.env` and the database file are ignored by Git.
