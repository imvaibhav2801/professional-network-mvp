from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.health import router as health_router
from app.api.profiles import router as profiles_router

app = FastAPI(title=settings.app_name, version="0.1.0")

# Development origins only. Replace with deployed frontend origins before production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(profiles_router, prefix=settings.api_v1_prefix)


@app.get("/")
def root():
    return {"message": "Professional Network API", "docs": "/docs"}
