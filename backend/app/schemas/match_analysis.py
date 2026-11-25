import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.extracted_skill import SkillEvidence


class MissingSkill(BaseModel):
    skill: str = Field(..., description="Canonical name from the skill dictionary")
    w_req: float = Field(..., description="Requirement weight given by the offer section")
    offer_evidence: list[SkillEvidence] = Field(..., description="Lines of the offer that require the skill")


class MatchedSkill(MissingSkill):
    match_strength: float = Field(..., description="m(r): weight of the CV evidence or the profile-only strength")
    source: Literal["cv", "implied", "profile"] = Field(
        ...,
        description=(
            "cv: written in the CV; implied: inferred from another CV skill; profile: from the skill profile. "
            "implied and profile are hints: the candidate has the skill, but this CV does not state it"
        )
    )
    cv_evidence: list[SkillEvidence] = Field(..., description="Lines of the CV behind the match, empty for profile")


class MatchAnalysisBase(BaseModel):
    cv_id: uuid.UUID = Field(..., description="ID of the analyzed CV")
    offer_id: uuid.UUID = Field(..., description="ID of the analyzed job offer")

class MatchAnalysisCreate(MatchAnalysisBase):
    pass

class MatchAnalysisSummary(MatchAnalysisBase):
    """
    Lightweight list item without the skill lists
    """
    id: uuid.UUID
    score_semantic: float
    score_skill: float
    score_final: float
    method_version: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class MatchAnalysisResponse(MatchAnalysisBase):
    id: uuid.UUID
    user_id: uuid.UUID
    score_semantic: float = Field(
        ...,
        ge=-1.0,
        le=1.0,
        description="Cosine similarity between CV and offer embeddings"
    )
    score_skill: float = Field(..., ge=0.0, le=1.0, description="Weighted coverage of required skills")
    score_final: float = Field(..., description="alpha * score_skill + (1 - alpha) * score_semantic")
    matched_skills: list[MatchedSkill] = Field(..., description="Required skills the candidate has (CV or profile)")
    missing_skills: list[MissingSkill] = Field(..., description="Required skills found neither in the CV nor in the profile")
    method_version: str = Field(..., description="Version of the matching algorithm")
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
