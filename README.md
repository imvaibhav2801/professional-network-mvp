# Crosslore

An industry-neutral professional networking and collaboration platform focused on purposeful introductions, knowledge exchange, mentorship and cross-industry collaboration — not job listings.

## Stack
- Frontend: Next.js App Router, TypeScript, Tailwind CSS
- Backend: FastAPI, SQLAlchemy 2, Pydantic
- Database: PostgreSQL in production; SQLite for local development
- Authentication: email/password with Argon2 password hashing and signed JWT access tokens
- AI: Gemini-powered profile matching, profile review, career planning and personalised Growth Compass recommendations (with transparent profile-based fallback)

## Repository
- `frontend/` — Next.js web application
- `backend/` — FastAPI API, persistence and domain logic
- `docs/` — architecture and product decisions

## Run locally

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
The API runs at http://localhost:8000 and interactive docs are at http://localhost:8000/docs. SQLite is created automatically as `crosslore.db` for local development.

### Frontend
```bash
cd frontend
npm install
npm run dev
```
The web app runs at http://localhost:3000.

## Backend environment
Copy `backend/.env.example` to `backend/.env`. For local development, the defaults work with SQLite. For production, set:
- `APP_ENV=production`
- `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME`
- `JWT_SECRET` to a unique random secret (at least 32 random bytes)
- `FRONTEND_URL` to the deployed Crosslore frontend origin

Never commit real secrets. The production startup check rejects the development JWT secret and SQLite.

## API foundation
All routes are under `/api/v1`.

| Method | Endpoint | Purpose | Auth |
|---|---|---|---|
| GET | `/health` | API health | No |
| POST | `/auth/register` | Create account + starter profile | No |
| POST | `/auth/login` | Obtain JWT access token | No |
| GET | `/auth/me` | Current account | Yes |
| GET | `/profiles/` | Search public profiles | No |
| GET | `/profiles/me` | Read own profile | Yes |
| PUT | `/profiles/me` | Create/update own profile | Yes |
| POST | `/connections/` | Send a contextual connection request | Yes |
| GET | `/connections/` | List sent and received requests | Yes |
| PATCH | `/connections/{id}` | Accept or decline an incoming request | Yes |

Send authenticated requests with `Authorization: Bearer <access_token>`.

## Current implementation status
- Persistent user, profile and connection-request models are in place.
- Registration, login and current-user authentication endpoints are implemented.
- Profile editing and basic profile discovery are implemented.
- Connection requests can be sent, listed, accepted and declined.
- Frontend interactions are still preview-only until the API is connected.
- AI endpoints include profile-aware growth recommendations matched against current events and opportunity listings; configure `GEMINI_API_KEY` on the backend for generative output. Without it, transparent profile-based suggestions remain available.

## Deployment notes
Deploy the backend as a separate Render web service using `backend/` as the root directory. Build/install command: `pip install -r requirements.txt`. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Attach a managed PostgreSQL database and configure the environment variables above. Deploy the frontend separately on Vercel with `frontend/` as its root directory.
