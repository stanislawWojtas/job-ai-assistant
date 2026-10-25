from sqlalchemy.orm import Session

from app.models.job_offer import JobOffer


class JobOfferRepository:
    """
    Data access for job offers. Never commits - transaction control belongs to the service layer
    """

    def __init__(self, db: Session):
        self.db = db

    def add(self, job_offer: JobOffer) -> JobOffer:
        self.db.add(job_offer)
        self.db.flush()
        return job_offer
