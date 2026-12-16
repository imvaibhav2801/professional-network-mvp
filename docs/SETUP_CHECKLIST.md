# Backend setup checklist

- [x] FastAPI application and versioned API prefix
- [x] SQLAlchemy persistence layer (SQLite local / PostgreSQL production)
- [x] User, profile and connection-request data models
- [x] Argon2 password hashing and JWT authentication
- [x] Registration, login and current-user endpoints
- [x] Profile create/update/read and public search endpoints
- [x] Connection request send/list/accept/decline endpoints
- [x] CORS configuration through FRONTEND_URL
- [ ] Create managed PostgreSQL database for deployed environment
- [ ] Add production environment variables in Render
- [ ] Deploy backend and verify /health and /docs
- [ ] Connect Next.js authentication and profile screens to API
- [ ] Add email verification, password reset and rate limiting
- [ ] Add Alembic migrations and automated integration tests
- [ ] Build AI matching and messaging services
