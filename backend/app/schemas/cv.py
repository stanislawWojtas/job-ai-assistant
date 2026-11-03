import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.extracted_skill import ExtractedSkill


class CVDocumentBase(BaseModel):
    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Name of the CV variant (e.g. Backend CV)"
    )
    content: str = Field(
        ...,
        min_length=50,
        description="Full text content of the CV"
    )

class CVDocumentCreate(CVDocumentBase):
    pass

class CVDocumentUpdate(BaseModel):
    """
    Partial update - only the fields sent by the client are changed
    """
    name: str | None = Field(None, min_length=1, max_length=100)
    content: str | None = Field(None, min_length=50)

    @field_validator("name", "content")
    @classmethod
    def reject_explicit_null(cls, value: str | None) -> str:
        # Runs only for fields present in the request; the columns are NOT NULL
        if value is None:
            raise ValueError("Field cannot be null")
        return value

class CVDocumentSummary(BaseModel):
    """
    Lightweight list item without the full CV text
    """
    id: uuid.UUID
    name: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CVDocumentResponse(CVDocumentBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    extracted_skills: list[ExtractedSkill] | None = Field(None, description="Skills detected in the CV")
    model_config = ConfigDict(from_attributes=True)
