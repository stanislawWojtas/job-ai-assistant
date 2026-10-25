import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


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

class CVDocumentResponse(CVDocumentBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    extracted_skills: list[str] | None = Field(None, description="Skills detected in the CV")
    model_config = ConfigDict(from_attributes=True)
