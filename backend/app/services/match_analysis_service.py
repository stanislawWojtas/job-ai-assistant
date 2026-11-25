import uuid

from sqlalchemy.orm import Session

from app.core.constants import MATCH_METHOD_VERSION, SKILL_SCORE_WEIGHT
from app.models.match_analysis import MatchAnalysis
from app.repositories.cv_repository import CVRepository
from app.repositories.job_offer_repository import JobOfferRepository
from app.repositories.match_analysis_repository import MatchAnalysisRepository
from app.repositories.user_skill_repository import UserSkillRepository
from app.schemas.extracted_skill import ExtractedSkill
from app.schemas.match_analysis import MatchAnalysisCreate
from app.services.cv_service import CVNotFound
from app.services.job_offer_service import JobOfferNotFound
from app.services.skill_matcher import match_skills


class MatchAnalysisNotFound(Exception):
    pass


class DocumentNotProcessed(Exception):
    pass


class OfferHasNoSkills(Exception):
    pass


class MatchAnalysisService:
    def __init__(
            self,
            db: Session,
            analyses: MatchAnalysisRepository,
            cvs: CVRepository,
            job_offers: JobOfferRepository,
            user_skills: UserSkillRepository
    ):
        self.db = db
        self.analyses = analyses
        self.cvs = cvs
        self.job_offers = job_offers
        self.user_skills = user_skills

    def create_analysis(self, user_id: uuid.UUID, payload: MatchAnalysisCreate) -> MatchAnalysis:
        """
        Scores the CV against the offer from their stored skills and embeddings; the extractor and the embedder
        are not run again. Raises CVNotFound, JobOfferNotFound, DocumentNotProcessed or OfferHasNoSkills.
        """
        cv = self.cvs.get_for_user(payload.cv_id, user_id)
        if cv is None:
            raise CVNotFound
        offer = self.job_offers.get_for_user(payload.offer_id, user_id)
        if offer is None:
            raise JobOfferNotFound

        score_semantic = self.analyses.semantic_similarity(cv.id, offer.id, user_id)
        # Rows saved before skill extraction and embeddings were added have no derived data
        if score_semantic is None or cv.extracted_skills is None or offer.extracted_skills is None:
            raise DocumentNotProcessed
        # Without requirements the skill score is undefined (division by zero), not zero
        if not offer.extracted_skills:
            raise OfferHasNoSkills

        profile = {skill.name for skill in self.user_skills.list_skills_for_user(user_id)}
        skill_match = match_skills(
            [ExtractedSkill.model_validate(skill) for skill in offer.extracted_skills],
            [ExtractedSkill.model_validate(skill) for skill in cv.extracted_skills],
            profile
        )

        analysis = MatchAnalysis(
            user_id=user_id,
            cv_id=cv.id,
            offer_id=offer.id,
            score_semantic=score_semantic,
            score_skill=skill_match.score,
            score_final=SKILL_SCORE_WEIGHT * skill_match.score + (1 - SKILL_SCORE_WEIGHT) * score_semantic,
            matched_skills=[skill.model_dump() for skill in skill_match.matched],
            missing_skills=[skill.model_dump() for skill in skill_match.missing],
            method_version=MATCH_METHOD_VERSION
        )
        self.analyses.add(analysis)
        self.db.commit()
        self.db.refresh(analysis)
        return analysis

    def list_analyses(
            self,
            user_id: uuid.UUID,
            cv_id: uuid.UUID | None,
            offer_id: uuid.UUID | None
    ) -> list[MatchAnalysis]:
        return self.analyses.list_for_user(user_id, cv_id, offer_id)

    def get_analysis(self, analysis_id: uuid.UUID, user_id: uuid.UUID) -> MatchAnalysis:
        analysis = self.analyses.get_for_user(analysis_id, user_id)
        if analysis is None:
            raise MatchAnalysisNotFound
        return analysis

    def delete_analysis(self, analysis_id: uuid.UUID, user_id: uuid.UUID) -> None:
        analysis = self.get_analysis(analysis_id, user_id)
        self.analyses.delete(analysis)
        self.db.commit()
