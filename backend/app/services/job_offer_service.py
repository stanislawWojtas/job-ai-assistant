import uuid

from sqlalchemy.orm import Session

from app.models.job_offer import JobOffer
from app.repositories.job_offer_repository import JobOfferRepository
from app.repositories.skill_repository import SkillRepository
from app.schemas.job_offer import JobOfferCreate, JobOfferUpdate
from app.services.skill_extractor import extract_skills
from app.services.text_embedder import embed_text


class JobOfferNotFound(Exception):
    pass


class JobOfferService:
    def __init__(self, db: Session, job_offers: JobOfferRepository, skills: SkillRepository):
        self.db = db
        self.job_offers = job_offers
        self.skills = skills

    def create_job_offer(self, user_id: uuid.UUID, payload: JobOfferCreate) -> JobOffer:
        job_offer = JobOffer(
            title=payload.title,
            company=payload.company,
            description=payload.description,
            user_id=user_id,
            embedding=embed_text(payload.description),
            extracted_skills=self._extract_skills(payload.description)
        )
        self.job_offers.add(job_offer)
        self.db.commit()
        self.db.refresh(job_offer)
        return job_offer

    def list_job_offers(self, user_id: uuid.UUID) -> list[JobOffer]:
        return self.job_offers.list_for_user(user_id)

    def get_job_offer(self, job_offer_id: uuid.UUID, user_id: uuid.UUID) -> JobOffer:
        job_offer = self.job_offers.get_for_user(job_offer_id, user_id)
        if job_offer is None:
            raise JobOfferNotFound
        return job_offer

    def update_job_offer(self, job_offer_id: uuid.UUID, user_id: uuid.UUID, payload: JobOfferUpdate) -> JobOffer:
        job_offer = self.get_job_offer(job_offer_id, user_id)
        changes = payload.model_dump(exclude_unset=True)

        if "description" in changes and changes["description"] != job_offer.description:
            # Derived data no longer matches the text.
            job_offer.embedding = embed_text(changes["description"])
            job_offer.extracted_skills = self._extract_skills(changes["description"])

        for field, value in changes.items():
            setattr(job_offer, field, value)

        self.db.commit()
        self.db.refresh(job_offer)
        return job_offer

    def delete_job_offer(self, job_offer_id: uuid.UUID, user_id: uuid.UUID) -> None:
        job_offer = self.get_job_offer(job_offer_id, user_id)
        self.job_offers.delete(job_offer)
        self.db.commit()

    def _extract_skills(self, description: str) -> list[dict]:
        extracted = extract_skills(description, "offer", self.skills.list_all())
        return [skill.model_dump() for skill in extracted]
