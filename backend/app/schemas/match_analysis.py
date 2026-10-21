import uuid

from pydantic import BaseModel, ConfigDict, Field


class MatchAnalysisBase(BaseModel):
    cv_id: uuid.UUID = Field(..., description="ID of the analyzed CV")
    offer_id: uuid.UUID = Field(..., description="ID of the analyzed job offer")

class MatchAnalysisCreate(MatchAnalysisBase):
    pass

class MatchAnalysisResponse(MatchAnalysisBase):
    id: uuid.UUID
    user_id: uuid.UUID
    missing_skills: str = Field(..., description="Skills required by the offer but missing in the CV")
    cosine_similarity: float = Field(
        ...,
        ge=-1.0,
        le=1.0,
        description="Cosine similarity between CV and offer embeddings"
    )
    model_config = ConfigDict(from_attributes=True)
