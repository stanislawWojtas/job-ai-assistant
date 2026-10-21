import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Text, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, Mapped, mapped_column
from pgvector.sqlalchemy import Vector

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

    content: Mapped[str] = mapped_column(Text, nullable=False)

    #TODO: sprawdź czy wektor powiniene miec dimension 384 - bo na razie tak na sztywno
    content_embeddings: Mapped[list[float]] = mapped_column(Vector(384), nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="cv_documents")

    match_analyses: Mapped[list["MatchAnalysis"]] = relationship("MatchAnalysis", back_populates="cv", cascade="all, delete-orphan")