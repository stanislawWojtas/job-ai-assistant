from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SkillBase(BaseModel):
    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Skill name (e.g. Python, Docker)"
    )
    aliases: list[str] = Field(..., description="Synonyms (e.g. JS for JavaScript)")
    implies: list[str] = Field(..., description="Names of directly implied skills (e.g. JavaScript for TypeScript)")
    category: str | None = Field(None, max_length=50, description="Skill category (e.g. language, framework)")

class SkillSeedEntry(SkillBase):
    """
    One entry of the skill dictionary file.
    """
    category: Literal[
        "language",
        "framework",
        "data_ml",
        "database",
        "cloud",
        "devops",
        "testing",
        "tool",
        "practice"
    ]
    model_config = ConfigDict(extra="forbid")

class SkillResponse(SkillBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
