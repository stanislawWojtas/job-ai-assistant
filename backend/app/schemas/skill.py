from pydantic import BaseModel, ConfigDict, Field


class SkillBase(BaseModel):
    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Skill name (e.g. Python, Docker)"
    )

class SkillCreate(SkillBase):
    pass

class SkillResponse(SkillBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
