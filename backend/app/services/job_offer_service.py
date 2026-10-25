import uuid

from sqlalchemy.orm import Session

from app.models.job_offer import JobOffer
from app.repositories.job_offer_repository import JobOfferRepository
from app.schemas.job_offer import JobOfferCreate


class JobOfferService:
    def __init__(self, db: Session, job_offers: JobOfferRepository):
        self.db = db
        self.job_offers = job_offers

    def create_job_offer(self, user_id: uuid.UUID, payload: JobOfferCreate) -> JobOffer:
        job_offer = JobOffer(
            title=payload.title,
            company=payload.company,
            description=payload.description,
            user_id=user_id
        )
        self.job_offers.add(job_offer)
        self.db.commit()
        self.db.refresh(job_offer)
        return job_offer
