import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String, Text, DateTime, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship, Mapped, mapped_column
from pgvector.sqlalchemy import Vector

from app.core.constants import EMBEDDING_DIM
from app.core.database import Base

class CVDocument(Base):
    __tablename__= "cv_documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)

    # Name of the CV variant, e.g. "Backend CV"
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Embedding size depends on the chosen embedding model, see EMBEDDING_DIM
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM), nullable=True)

    # Output of app.services.skill_extractor: dumped ExtractedSkill items with weight and evidence
    extracted_skills: Mapped[list[dict] | None] = mapped_column(JSONB, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="cv_documents")

    match_analyses: Mapped[list["MatchAnalysis"]] = relationship("MatchAnalysis", back_populates="cv", cascade="all, delete-orphan")
