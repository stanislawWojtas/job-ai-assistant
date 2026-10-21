import uuid
from datetime import datetime

from sqlalchemy import UUID, Text, DateTime, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class InterviewSimulation(Base):
    __tablename__="interview_simulations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        default=uuid.uuid4,
        primary_key=True,
        index=True
    )

    transcript: Mapped[str] = mapped_column(Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    match_analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="match_analyses.id"), nullable=False)

    match_analysis: Mapped["MatchAnalysis"] = relationship("MatchAnalysis", back_populates="interview_simulations")