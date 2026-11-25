import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, load_only

from app.models.cv import CVDocument
from app.models.job_offer import JobOffer
from app.models.match_analysis import MatchAnalysis


class MatchAnalysisRepository:
    """
    Data access for match analyses. Never commits - transaction control belongs to the service layer.
    Every read is scoped by user_id in the query itself to prevent IDOR.
    """

    def __init__(self, db: Session):
        self.db = db

    def add(self, analysis: MatchAnalysis) -> MatchAnalysis:
        self.db.add(analysis)
        self.db.flush()
        return analysis

    def get_for_user(self, analysis_id: uuid.UUID, user_id: uuid.UUID) -> MatchAnalysis | None:
        return self.db.scalar(
            select(MatchAnalysis).where(MatchAnalysis.id == analysis_id, MatchAnalysis.user_id == user_id)
        )

    def list_for_user(
            self,
            user_id: uuid.UUID,
            cv_id: uuid.UUID | None,
            offer_id: uuid.UUID | None
    ) -> list[MatchAnalysis]:
        query = (
            select(MatchAnalysis)
            # List view needs only summary fields; skip the skill lists
            .options(load_only(
                MatchAnalysis.id,
                MatchAnalysis.cv_id,
                MatchAnalysis.offer_id,
                MatchAnalysis.score_semantic,
                MatchAnalysis.score_skill,
                MatchAnalysis.score_final,
                MatchAnalysis.method_version,
                MatchAnalysis.created_at
            ))
            .where(MatchAnalysis.user_id == user_id)
            .order_by(MatchAnalysis.created_at.desc(), MatchAnalysis.id)
        )
        if cv_id is not None:
            query = query.where(MatchAnalysis.cv_id == cv_id)
        if offer_id is not None:
            query = query.where(MatchAnalysis.offer_id == offer_id)
        return list(self.db.scalars(query))

    def delete(self, analysis: MatchAnalysis) -> None:
        # ORM delete (not bulk DELETE) so relationship cascades remove dependent cover letters
        self.db.delete(analysis)
        self.db.flush()

    def semantic_similarity(self, cv_id: uuid.UUID, offer_id: uuid.UUID, user_id: uuid.UUID) -> float | None:
        """
        Cosine similarity of the stored CV and offer embeddings, computed by pgvector (1 - the <=> distance).
        None when either embedding is missing.
        """
        return self.db.scalar(
            select(1 - CVDocument.embedding.cosine_distance(JobOffer.embedding))
            .select_from(CVDocument)
            .join(JobOffer, JobOffer.id == offer_id)
            .where(CVDocument.id == cv_id, CVDocument.user_id == user_id, JobOffer.user_id == user_id)
        )
