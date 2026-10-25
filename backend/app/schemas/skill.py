from pydantic import BaseModel, ConfigDict, Field


class SkillBase(BaseModel):
    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Skill name (e.g. Python, Docker)"
    )
    aliases: list[str] = Field(default_factory=list, description="Synonyms (e.g. JS for JavaScript)")
    category: str | None = Field(None, max_length=50, description="Skill category (e.g. language, framework)")

class SkillCreate(SkillBase):
    pass

class SkillResponse(SkillBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
