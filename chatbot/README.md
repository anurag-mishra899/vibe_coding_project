# Vibe Coding Chatbot

A minimal chatbot proof of concept that pairs a FastAPI backend with a React + Shadcn UI frontend. The backend now exposes session-aware chat endpoints powered by Azure OpenAI, while the frontend renders a polished chat experience with saved conversations, rich formatting, and a responsive layout.

## Quick Start

```bash
# from the project root
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/create_db.py  # ensures backend/data/chatbot.db exists with tables
python scripts/init_db.py  # creates SQLite DB + seed user
python run.py  # starts uvicorn on http://localhost:8000
```

In another terminal:

```bash
cd frontend
npm install
npm run dev  # opens the React UI on http://localhost:5173
```

Sign in with the credentials created via `python scripts/init_db.py` (defaults: `admin` / `change-me`).

> **Security note:** Passwords are stored in plain text for this prototype. Do not reuse real credentials in non-development environments.
> Running `python scripts/init_db.py` again will update the seed user's password if they already exist.

## Project Structure

- `backend/` - FastAPI application, dependency list, and Pytest coverage.
- `frontend/` - Vite + React + Tailwind + Shadcn UI chat client.

## Backend

### Requirements

- Python 3.10+

### Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

There is a sample `devconfig.yaml` under `backend/` that demonstrates how to
store API credentials and a custom system prompt for local development. Values
loaded from environment variables always override the YAML entries. SQLite data
is persisted under `backend/data/chatbot.db` by default (created automatically).

#### Environment variables

Create a `.env` file in `backend/` (or export variables) to configure auth, the database, and Azure OpenAI access:

- **Database**
  - `DATABASE_URL` (default `sqlite:///./chatbot.db`)
  - `DB_ECHO` (`true` to log SQL)
- **Authentication**
  - `JWT_SECRET_KEY` (set a secure value in production)
  - `JWT_ALGORITHM` (default `HS256`)
  - `ACCESS_TOKEN_EXPIRE_MINUTES` (default `60`)
- **Azure OpenAI**
  - `AZURE_OPENAI_API_KEY`
  - `AZURE_OPENAI_ENDPOINT` (e.g. `https://your-resource.openai.azure.com/`)
  - `AZURE_OPENAI_DEPLOYMENT`
  - `AZURE_OPENAI_API_VERSION` (default `2024-02-01`)
- **Prompts**
  - `SYSTEM_PROMPT` (optional override for the finance persona)

After installation you can run `python scripts/init_db.py` to seed a local user (defaults: `admin` / `change-me`).

### Run Locally

```bash
uvicorn app.main:app --reload --port 8000
```

Or use the helper script:

```bash
python run.py
```

### Tests

```bash
pytest
```

## Frontend

### Requirements

- Node.js 18+

### Setup

```bash
cd frontend
cp .env.example .env
npm install
```

Set `VITE_API_URL` in `.env` if the backend is running on a non-default URL.

### Run Locally

```bash
npm run dev
```

The dev server defaults to `http://localhost:5173`. Ensure the backend is accessible at `http://localhost:8000` (or update `.env` accordingly).

### Build

```bash
npm run build
```

## API Contract

- `POST /auth/login` – returns `{ token: { access_token, token_type }, profile }`.
- `POST /auth/signup` – creates a new user account.
- `POST /auth/logout` – stateless endpoint; clients should discard the token.
- `GET /users/me` – retrieves the authenticated user profile.
- `PATCH /users/me` – updates `full_name`, `email`, and/or `avatar_url`.
- `GET /sessions` – lists the user’s chat sessions (most recent first).
- `POST /sessions` - creates a new chat session (optional `title`).
- `GET /sessions/{id}/messages` - returns all messages for the specified session.
- `POST /sessions/{id}/messages` - sends a question; response includes the stored user and assistant messages.
- `POST /answer` *(legacy)* - submits `{ "question": "string" }`, returns `{ "answer": "string" }`.

All endpoints except `/auth/login` require a Bearer token in the `Authorization` header. Chat responses stream tokens directly from the configured Azure OpenAI deployment (with graceful fallbacks if unreachable). Prefer the session routes for new integrations.
## Prompt Management

- `backend/app/prompts.py` centralises reusable instructions. The default prompt
  is tuned for a finance-only assistant that declines out-of-scope questions.
- Override the prompt via `SYSTEM_PROMPT` or by editing
  `backend/devconfig.yaml` during local development.

## Next Steps

- Add refresh tokens or session revocation to strengthen authentication.
- Expand automated coverage (frontend unit tests + end-to-end auth/chat flows).
- Allow renaming/archiving chat sessions and expose analytics for frequent topics.

