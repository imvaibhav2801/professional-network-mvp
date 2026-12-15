# Professional Network MVP

Temporary project name: `professional-network-mvp`

An industry-neutral professional discovery and collaboration platform.

## MVP build order
1. Foundation and configuration
2. Authentication and onboarding
3. Professional profiles
4. Search and discovery
5. AI matching and explanations
6. Connection requests and messaging
7. Collaboration workflows and safety

## Stack
- Frontend: Next.js App Router, TypeScript, Tailwind CSS
- Backend: Python, FastAPI, Pydantic
- Database: PostgreSQL (pgvector planned for semantic matching)
- Auth: Supabase Auth (to be configured)
- AI: provider-agnostic embedding and LLM adapters

## Repository layout
- `frontend/` — web application
- `backend/` — API and domain modules
- `docs/` — architecture and product decisions

## Local development

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
API docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```
App: http://localhost:3000

Environment variables are documented in each app's `.env.example`.
No secrets should be committed.
