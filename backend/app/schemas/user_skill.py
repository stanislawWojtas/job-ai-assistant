import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.skill import SkillResponse


class UserSkillBase(BaseModel):
    skill_id: int = Field(..., description="ID of the skill from the dictionary")

class UserSkillCreate(UserSkillBase):
    pass

class UserSkillResponse(UserSkillBase):
    user_id: uuid.UUID
    skill: SkillResponse
    model_config = ConfigDict(from_attributes=True)
