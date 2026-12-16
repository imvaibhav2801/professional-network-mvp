from pydantic import BaseModel, Field, ConfigDict

class ProfileFields(BaseModel):
    display_name: str = Field(min_length=2, max_length=80)
    headline: str = Field(default="", max_length=160)
    industry: str = Field(default="", max_length=80)
    role: str = Field(default="", max_length=100)
    location: str = Field(default="", max_length=120)
    skills: list[str] = Field(default_factory=list, max_length=30)
    interests: list[str] = Field(default_factory=list, max_length=30)
    collaboration_goals: list[str] = Field(default_factory=list, max_length=20)
    about: str = Field(default="", max_length=2000)

class ProfileCreate(ProfileFields):
    pass

class ProfileRead(ProfileFields):
    id: int
    user_id: int
    model_config = ConfigDict(from_attributes=True)
