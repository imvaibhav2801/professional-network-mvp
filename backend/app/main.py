from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from sqlalchemy import inspect, text
from app.db import Base, engine
from app.api.health import router as health_router
from app.api.privacy import router as privacy_router
from app.api.auth import router as auth_router
from app.api.security import router as security_router
from app.api.profiles import router as profiles_router
from app.api.connections import router as connections_router
from app.api.warm_introductions import router as warm_introductions_router
from app.api.topics import router as topics_router
from app.api.stories import router as stories_router
from app.api.community import router as community_router
from app.api.ai import router as ai_router
from app.api.next_features import router as next_features_router
from app.api.accounts import router as accounts_router
from app.api.google_auth import router as google_router
from app.api.profile_extra import router as profile_extra_router
from app.api.engagement import router as engagement_router
from app.api.social import router as social_router
from app.api.professional import router as professional_router
from app.api.ecosystem import router as ecosystem_router
from app.api.hub import router as hub_router
from app.api.institutions import router as institutions_router
from app.api.agencies import router as agencies_router
from app.api.trust import router as trust_router
from app.api.ask import router as ask_router
from app.api.gallery import router as gallery_router
from app.api.gigs import router as gigs_router
from app.api.engage import router as engage_router
from app.api.engage_plus import router as engage_plus_router
from app.api.public import router as public_router
from app.api.admin import router as admin_router
from app.api.reviews import router as reviews_router
from app.api.payments import router as payments_router
from app.api.payouts import router as payouts_router
from app.api.push import router as push_router
from app.services import push as push_service
from app.api.twofa import router as twofa_router
from app.api.data_rights import router as data_rights_router
from app.api.scheduling import router as scheduling_router
from app.api.insights import router as insights_router
from app.api.learning import router as learning_router
from app.api.client_errors import router as client_errors_router
import app.models  # noqa: F401 - registers ORM models with Base.metadata

if settings.sentry_dsn:
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
    sentry_sdk.init(dsn=settings.sentry_dsn, integrations=[FastApiIntegration(), SqlalchemyIntegration()], traces_sample_rate=0.05, send_default_pii=False)

app = FastAPI(title=settings.app_name, version="0.2.0", description="Crosslore professional discovery and collaboration API")

origins = list({settings.frontend_url, "http://localhost:3000", "http://127.0.0.1:3000"})
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https://[a-zA-Z0-9-]+-heeben\.vercel\.app|https://crosslore(?:-[a-zA-Z0-9-]+)?\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(client_errors_router, prefix=settings.api_v1_prefix)
app.include_router(privacy_router, prefix=settings.api_v1_prefix)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(security_router, prefix=settings.api_v1_prefix)
app.include_router(profiles_router, prefix=settings.api_v1_prefix)
app.include_router(connections_router, prefix=settings.api_v1_prefix)
app.include_router(warm_introductions_router, prefix=settings.api_v1_prefix)
app.include_router(topics_router, prefix=settings.api_v1_prefix)
app.include_router(stories_router, prefix=settings.api_v1_prefix)
app.include_router(community_router, prefix=settings.api_v1_prefix)
app.include_router(ai_router, prefix=settings.api_v1_prefix)
app.include_router(next_features_router, prefix=settings.api_v1_prefix)
app.include_router(accounts_router, prefix=settings.api_v1_prefix)
app.include_router(google_router, prefix=settings.api_v1_prefix)
app.include_router(profile_extra_router, prefix=settings.api_v1_prefix)
app.include_router(engagement_router, prefix=settings.api_v1_prefix)
app.include_router(social_router, prefix=settings.api_v1_prefix)
app.include_router(professional_router, prefix=settings.api_v1_prefix)
app.include_router(ecosystem_router, prefix=settings.api_v1_prefix)
app.include_router(hub_router, prefix=settings.api_v1_prefix)
app.include_router(institutions_router, prefix=settings.api_v1_prefix)
app.include_router(agencies_router, prefix=settings.api_v1_prefix)
app.include_router(trust_router, prefix=settings.api_v1_prefix)
app.include_router(learning_router, prefix=settings.api_v1_prefix)
app.include_router(insights_router, prefix=settings.api_v1_prefix)
app.include_router(ask_router, prefix=settings.api_v1_prefix)
app.include_router(gallery_router, prefix=settings.api_v1_prefix)
app.include_router(gigs_router, prefix=settings.api_v1_prefix)
app.include_router(engage_router, prefix=settings.api_v1_prefix)
app.include_router(engage_plus_router, prefix=settings.api_v1_prefix)
app.include_router(public_router, prefix=settings.api_v1_prefix)
app.include_router(admin_router, prefix=settings.api_v1_prefix)
app.include_router(reviews_router, prefix=settings.api_v1_prefix)
app.include_router(payments_router, prefix=settings.api_v1_prefix)
app.include_router(payouts_router, prefix=settings.api_v1_prefix)
app.include_router(push_router, prefix=settings.api_v1_prefix)
push_service.register_hooks()
app.include_router(twofa_router, prefix=settings.api_v1_prefix)
app.include_router(data_rights_router, prefix=settings.api_v1_prefix)
app.include_router(scheduling_router, prefix=settings.api_v1_prefix)

@app.on_event("startup")
def create_tables():
    # Refuse unsafe deployment defaults when production mode is explicitly enabled.
    if settings.app_env == "production":
        if settings.jwt_secret == "change-this-development-secret-before-deploying":
            raise RuntimeError("Set a unique JWT_SECRET before running in production")
        if not settings.database_url.startswith(("postgres://", "postgresql://", "postgresql+psycopg://")):
            raise RuntimeError("Production must use PostgreSQL; configure DATABASE_URL")
    # Lightweight MVP bootstrap. Use Alembic migrations before production scale.
    Base.metadata.create_all(bind=engine)
    columns = {column['name'] for column in inspect(engine).get_columns('profiles')}
    with engine.begin() as connection:
        if 'latitude' not in columns: connection.execute(text('ALTER TABLE profiles ADD COLUMN latitude FLOAT'))
        if 'longitude' not in columns: connection.execute(text('ALTER TABLE profiles ADD COLUMN longitude FLOAT'))
        if 'nearby_discovery_enabled' not in columns: connection.execute(text('ALTER TABLE profiles ADD COLUMN nearby_discovery_enabled BOOLEAN NOT NULL DEFAULT FALSE'))

@app.get("/")
def root():
    return {"message": "Crosslore API", "version": "0.2.0", "docs": "/docs"}
