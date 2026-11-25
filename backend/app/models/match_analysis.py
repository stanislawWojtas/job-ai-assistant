import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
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

    # Cosine similarity between the whole CV and the whole offer embeddings
    score_semantic: Mapped[float] = mapped_column(Float, nullable=False)

    # Weighted coverage of the skills required by the offer (0-1)
    score_skill: Mapped[float] = mapped_column(Float, nullable=False)

    # Hybrid score combining the semantic and skill scores
    score_final: Mapped[float] = mapped_column(Float, nullable=False)

    # Dumped MatchedSkill items (app.schemas.match_analysis) copied with their evidence, so later edits
    # of the CV or the offer do not change the analysis
    matched_skills: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, server_default="[]")

    # Dumped MissingSkill items: required skills found neither in the CV nor in the skill profile
    missing_skills: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, server_default="[]")

    # Version of the matching algorithm, needed for evaluation.
    # No unique constraint on (cv_id, offer_id): one pair may have several analyses (method versions).
    method_version: Mapped[str] = mapped_column(String(20), nullable=False, server_default="v1")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="users.id"), nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="match_analyses")

    offer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="job_offers.id"), nullable=False)

    offer: Mapped["JobOffer"] = relationship("JobOffer", back_populates="match_analyses")

    cv_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(column="cv_documents.id"), nullable=False)

    cv: Mapped["CVDocument"] = relationship("CVDocument", back_populates="match_analyses")

    interview_simulations: Mapped[list["InterviewSimulation"]] = relationship("InterviewSimulation", back_populates="match_analysis", cascade="all, delete-orphan")

    cover_letters: Mapped[list["CoverLetter"]] = relationship("CoverLetter", back_populates="match_analysis", cascade="all, delete-orphan")
