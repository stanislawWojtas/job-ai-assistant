import uuid
from datetime import datetime

from sqlalchemy import UUID, Text, DateTime, func, ForeignKey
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

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="users.id"), nullable=False)
    
    user: Mapped["User"] = relationship("User", back_populates="cover_letters")

    match_analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="match_analyses.id"), nullable=False)

    match_analysis: Mapped["MatchAnalysis"] = relationship("MatchAnalysis", back_populates="cover_letters")
