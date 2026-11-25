import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CoverLetterDraft(BaseModel):
    """
    Response schema of the LLM (Structured Outputs). The system prompt describes each field;
    the service joins them into the letter text
    """
    greeting: str
    opening: str
    body_paragraphs: list[str]   # 1-3 items
    closing: str
    sign_off: str


class CoverLetterBase(BaseModel):
    match_analysis_id: uuid.UUID = Field(
        ...,
        description="ID of the match analysis the letter is generated from"
    )

class CoverLetterCreate(CoverLetterBase):
    pass

class CoverLetterUpdate(BaseModel):
    content: str = Field(..., min_length=1, description="New text of the letter, written by the user")

class CoverLetterResponse(CoverLetterBase):
    id: uuid.UUID
    user_id: uuid.UUID
    content: str = Field(..., description="Cover letter text")
    unsupported_skills: list[str] = Field(
        ...,
        description="Skills found in the letter that the analysis did not match; empty when the letter is faithful"
    )
    model: str = Field(..., description="Model that generated the letter")
    prompt_version: str = Field(..., description="Version of the prompt and the response schema")
    input_tokens: int
    output_tokens: int
    created_at: datetime
    updated_at: datetime | None = Field(None, description="Time of the last edit by the user, None if never edited")
    model_config = ConfigDict(from_attributes=True)
