# Repository Guidelines

## Project Structure & Module Organization
- `backend/` houses the FastAPI service: application modules under `app/`, authentication (`services/auth.py`, `security.py`, `dependencies.py`), database helpers (`database.py`, `models.py`), and tests in `backend/tests/`. SQLite files live under `backend/data/`; use `scripts/create_db.py` to create tables and `scripts/init_db.py` to seed users.
- `frontend/` contains the Vite React client with UI modules in `src/modules/`, shared UI primitives in `src/components/ui/`, utility helpers under `src/lib/`, and global styles in `src/styles/`.
- Documentation lives at the repository root (`README.md`, `AGENTS.md`).

## Build, Test, and Development Commands
- Backend setup & run: `cd backend && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && python scripts/init_db.py && python run.py`.
- Backend tests: `cd backend && pytest` (uses SQLite scratch DB; see helpers in `test_answer.py`).
- Frontend dev server: `cd frontend && npm install && npm run dev` (served on `http://localhost:5173`).
- Frontend build preview: `cd frontend && npm run build && npm run preview`.
- Streaming endpoints emit JSON lines; use `client.stream(...)` in pytest and a `fetch` reader in the UI to consume incremental tokens.

## Coding Style & Naming Conventions
- Python code follows Pydantic/FastAPI and SQLModel patterns; prefer type hints, dependency injection via `Depends`, and `Session` usage through `get_session`.
- React components use TypeScript (`.tsx`), functional components, React Router for navigation, and hooks; keep UI primitives in `src/components/ui/`.
- Tailwind classes drive styling; reuse Shadcn primitives to stay consistent.
- Use 4-space indentation for Python, 2 spaces for TypeScript/JSON.

## Testing Guidelines
- Backend tests rely on `pytest`; place new tests in `backend/tests/` with filenames like `test_<feature>.py`. Use the helpers in `test_answer.py` to spin up isolated SQLite databases and seed users.
- Mock Azure OpenAI or LangChain calls to avoid network usage; see monkeypatch examples around `AzureOpenAILLM`.
- Aim for coverage of core service logic (`ChatService`, API routes) when adding features.

## Commit & Pull Request Guidelines
- Write descriptive, imperative commit messages (e.g., "Add Azure OpenAI fallback handling").
- For pull requests, summarize changes, note testing performed (`pytest`, `npm run build`), and include screenshots for UI updates when practical.
- Link to relevant issues or task IDs and call out any configuration changes (env vars, devconfig updates).

## Security & Configuration Tips
- Never hard-code credentials; prefer `.env` or `devconfig.yaml` with overrides. Always set `JWT_SECRET_KEY` to a secure value outside local development.
- Passwords are stored in plain text for this prototype—keep sample credentials non-sensitive and rotate if leaked.
- Remember to update `scripts/init_db.py` seed data if the login UX changes (e.g., additional required fields).
- Frontend auth state lives in `AuthContext`; always use the provided `useAuth()` hook to access user data or tokens instead of touching `localStorage` directly.
