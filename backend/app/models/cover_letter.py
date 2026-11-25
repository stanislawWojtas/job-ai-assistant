import uuid
from datetime import datetime

from sqlalchemy import UUID, Text, DateTime, func, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CoverLetter(Base):
    __tablename__="cover_letters"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )

    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Skills the extractor finds in the content but the analysis did not match: a warning for the user
    # and the measure of letter faithfulness. Recomputed when the user edits the content
    unsupported_skills: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default="[]")

    # Model snapshot reported by the API, prompt version and token usage: needed to compare and cost letters
    model: Mapped[str] = mapped_column(String(50), nullable=False)

    prompt_version: Mapped[str] = mapped_column(String(20), nullable=False)

    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False)

    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # None until the user edits the letter, so unedited letters (pure model output) can be evaluated
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), onupdate=func.now(), nullable=True)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="users.id"), nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="cover_letters")

    match_analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="match_analyses.id"), nullable=False)

    match_analysis: Mapped["MatchAnalysis"] = relationship("MatchAnalysis", back_populates="cover_letters")
