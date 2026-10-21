import uuid
from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, UUID, Text, ForeignKey, DateTime, func

from app.core.database import Base


class JobOffer(Base):
    __tablename__="job_offers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )

    #TODO: Czy te pola powinny być nullable?
    title: Mapped[str] = mapped_column(String, nullable=False)

    description: Mapped[str] = mapped_column(Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="users.id"), nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="job_offers")

    match_analyses: Mapped[list["MatchAnalysis"]] = relationship("MatchAnalysis", back_populates="offer", cascade="all, delete-orphan")