import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MatchAnalysisBase(BaseModel):
    cv_id: uuid.UUID = Field(..., description="ID of the analyzed CV")
    offer_id: uuid.UUID = Field(..., description="ID of the analyzed job offer")

class MatchAnalysisCreate(MatchAnalysisBase):
    pass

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
    score_final: float = Field(..., description="Hybrid match score")
    matched_skills: list[str] = Field(..., description="Skills required by the offer and present in the CV")
    missing_skills: list[str] = Field(..., description="Skills required by the offer but missing in the CV")
    method_version: str = Field(..., description="Version of the matching algorithm")
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
