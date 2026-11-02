from app.schemas.cover_letter import CoverLetterBase, CoverLetterCreate, CoverLetterResponse
from app.schemas.cv import CVDocumentBase, CVDocumentCreate, CVDocumentResponse
from app.schemas.interview_simulation import (
    InterviewSimulationBase,
    InterviewSimulationCreate,
    InterviewSimulationResponse,
)
from app.schemas.job_offer import JobOfferBase, JobOfferCreate, JobOfferResponse
from app.schemas.match_analysis import MatchAnalysisBase, MatchAnalysisCreate, MatchAnalysisResponse
from app.schemas.skill import SkillBase, SkillResponse, SkillSeedEntry
from app.schemas.user import UserBase, UserCreate, UserResponse
from app.schemas.user_skill import UserSkillBase, UserSkillCreate, UserSkillResponse

__all__ = [
    "CoverLetterBase", "CoverLetterCreate", "CoverLetterResponse",
    "CVDocumentBase", "CVDocumentCreate", "CVDocumentResponse",
    "InterviewSimulationBase", "InterviewSimulationCreate", "InterviewSimulationResponse",
    "JobOfferBase", "JobOfferCreate", "JobOfferResponse",
    "MatchAnalysisBase", "MatchAnalysisCreate", "MatchAnalysisResponse",
    "SkillBase", "SkillResponse", "SkillSeedEntry",
    "UserBase", "UserCreate", "UserResponse",
    "UserSkillBase", "UserSkillCreate", "UserSkillResponse",
]
