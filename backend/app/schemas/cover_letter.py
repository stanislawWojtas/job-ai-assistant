import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CoverLetterBase(BaseModel):
    match_analysis_id: uuid.UUID = Field(
        ...,
        description="ID of the match analysis the letter is generated from"
    )

class CoverLetterCreate(CoverLetterBase):
    pass

class CoverLetterResponse(CoverLetterBase):
    id: uuid.UUID
    user_id: uuid.UUID
    content: str = Field(..., description="Generated cover letter text")
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
