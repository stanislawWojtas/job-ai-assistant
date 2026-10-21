import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CVDocumentBase(BaseModel):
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
    model_config = ConfigDict(from_attributes=True)
