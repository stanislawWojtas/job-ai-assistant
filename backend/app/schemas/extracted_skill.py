from pydantic import BaseModel, Field


class SkillEvidence(BaseModel):
    section: str = Field(..., description="Section of the text (e.g. experience, requirements, unknown)")
    snippet: str = Field(..., description="Line of the text the skill was found in")


class ExtractedSkill(BaseModel):
    skill: str = Field(..., description="Canonical name from the skill dictionary")
    weight: float = Field(..., description="CV: strength of the evidence. Offer: requirement weight (w_req)")
    inferred: bool = Field(..., description="True when the skill comes only from the implies relation")
    evidence: list[SkillEvidence] = Field(..., description="Strongest evidence first")
