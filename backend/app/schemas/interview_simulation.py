import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class InterviewSimulationBase(BaseModel):
    match_analysis_id: uuid.UUID = Field(
        ...,
        description="ID of the match analysis the interview is based on"
    )

class InterviewSimulationCreate(InterviewSimulationBase):
    pass

class InterviewSimulationResponse(InterviewSimulationBase):
    id: uuid.UUID
    transcript: str = Field(..., description="Full transcript of the simulated interview")
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
