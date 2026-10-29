import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, load_only

from app.models.job_offer import JobOffer


class JobOfferRepository:
    """
    Data access for job offers. Never commits - transaction control belongs to the service layer.
    Every read is scoped by user_id in the query itself to prevent IDOR.
    """

    def __init__(self, db: Session):
        self.db = db

    def add(self, job_offer: JobOffer) -> JobOffer:
        self.db.add(job_offer)
        self.db.flush()
        return job_offer

    def get_for_user(self, job_offer_id: uuid.UUID, user_id: uuid.UUID) -> JobOffer | None:
        return self.db.scalar(
            select(JobOffer).where(JobOffer.id == job_offer_id, JobOffer.user_id == user_id)
        )

    def list_for_user(self, user_id: uuid.UUID) -> list[JobOffer]:
        return list(self.db.scalars(
            select(JobOffer)
            # List view needs only summary fields; skip heavy text and embedding columns
            .options(load_only(JobOffer.id, JobOffer.title, JobOffer.company, JobOffer.created_at))
            .where(JobOffer.user_id == user_id)
            .order_by(JobOffer.created_at.desc(), JobOffer.id)
        ))

    def delete(self, job_offer: JobOffer) -> None:
        # ORM delete (not bulk DELETE) so relationship cascades remove dependent match analyses
        self.db.delete(job_offer)
        self.db.flush()
