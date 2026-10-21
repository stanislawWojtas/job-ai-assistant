from pydantic import BaseModel, Field, ConfigDict
import uuid
from datetime import datetime

class JobOfferBase(BaseModel):
    title: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Role name (e.g. Junior Python Developer)"
    )
    description: str = Field(
        ...,
        min_length=20,
        description="Full description of the offer"
    )

class JobOfferCreate(JobOfferBase):
    pass

class JobOfferResponse(JobOfferBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)