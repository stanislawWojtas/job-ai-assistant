import uuid
from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, UUID, Text, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector

from app.core.constants import EMBEDDING_DIM
from app.core.database import Base


class JobOffer(Base):
    __tablename__="job_offers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )

    title: Mapped[str] = mapped_column(String(100), nullable=False)

    company: Mapped[str | None] = mapped_column(String(100), nullable=True)

    description: Mapped[str] = mapped_column(Text, nullable=False)

    # Embedding size depends on the chosen embedding model, see EMBEDDING_DIM
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM), nullable=True)

    # Output of app.services.skill_extractor: dumped ExtractedSkill items with weight and evidence
    extracted_skills: Mapped[list[dict] | None] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="users.id"), nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="job_offers")

    match_analyses: Mapped[list["MatchAnalysis"]] = relationship("MatchAnalysis", back_populates="offer", cascade="all, delete-orphan")
