from fastapi import APIRouter
from app.schemas.profile import ProfileCreate, ProfileRead

router = APIRouter(prefix="/profiles", tags=["profiles"])

# Temporary in-memory store for the foundation milestone only.
# Replace with PostgreSQL persistence before enabling real users.
_profiles: dict[str, ProfileRead] = {}


@router.post("/", response_model=ProfileRead, status_code=201)
def create_profile(payload: ProfileCreate):
    profile_id = str(len(_profiles) + 1)
    profile = ProfileRead(id=profile_id, **payload.model_dump())
    _profiles[profile_id] = profile
    return profile


@router.get("/", response_model=list[ProfileRead])
def list_profiles():
    return list(_profiles.values())
