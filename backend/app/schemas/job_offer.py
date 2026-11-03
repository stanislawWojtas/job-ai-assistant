from pydantic import BaseModel, Field, ConfigDict, field_validator
import uuid
from datetime import datetime

from app.schemas.extracted_skill import ExtractedSkill

class JobOfferBase(BaseModel):
    title: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Role name (e.g. Junior Python Developer)"
    )
    company: str | None = Field(
        None,
        max_length=100,
        description="Company offering the position"
    )
    description: str = Field(
        ...,
        min_length=20,
        description="Full description of the offer"
    )

class JobOfferCreate(JobOfferBase):
    pass

class JobOfferUpdate(BaseModel):
    """
    Partial update - only the fields sent by the client are changed.
    Sending company: null clears the company.
    """
    title: str | None = Field(None, min_length=3, max_length=100)
    company: str | None = Field(None, max_length=100)
    description: str | None = Field(None, min_length=20)

    @field_validator("title", "description")
    @classmethod
    def reject_explicit_null(cls, value: str | None) -> str:
        # Runs only for fields present in the request; the columns are NOT NULL
        if value is None:
            raise ValueError("Field cannot be null")
        return value

class JobOfferSummary(BaseModel):
    """
    Lightweight list item without the full offer description
    """
    id: uuid.UUID
    title: str
    company: str | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class JobOfferResponse(JobOfferBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    extracted_skills: list[ExtractedSkill] | None = Field(None, description="Skills detected in the offer")
    model_config = ConfigDict(from_attributes=True)
