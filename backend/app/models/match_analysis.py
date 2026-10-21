import uuid

from sqlalchemy import ForeignKey, Numeric, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class MatchAnalysis(Base):
    __tablename__= "match_analyses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )

    #TODO: Zmień aby missing skills było jsonem albo listą skilli
    missing_skills: Mapped[str] = mapped_column(Text, nullable=False)

    cosine_similarity: Mapped[float] = mapped_column(Numeric, nullable=False)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="users.id"), nullable=False)
    
    user: Mapped["User"] = relationship("User", back_populates="match_analyses")

    offer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="job_offers.id"), nullable=False)

    offer: Mapped["JobOffer"] = relationship("JobOffer", back_populates="match_analyses")

    cv_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="cv_documents.id"), nullable=False)

    cv: Mapped["CVDocument"] = relationship("CVDocument", back_populates="match_analyses")

    interview_simulations: Mapped[list["InterviewSimulation"]] = relationship("InterviewSimulation", back_populates="match_analysis", cascade="all, delete-orphan")

    cover_letters: Mapped[list["CoverLetter"]] = relationship("CoverLetter", back_populates="match_analysis", cascade="all, delete-orphan")