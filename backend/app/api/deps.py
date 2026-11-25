from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import (
    COVER_LETTER_RATE_LIMIT,
    COVER_LETTER_RATE_WINDOW_SECONDS,
    LOGIN_RATE_LIMIT,
    LOGIN_RATE_WINDOW_SECONDS,
)
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.cover_letter_repository import CoverLetterRepository
from app.repositories.cv_repository import CVRepository
from app.repositories.job_offer_repository import JobOfferRepository
from app.repositories.match_analysis_repository import MatchAnalysisRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.skill_repository import SkillRepository
from app.repositories.user_repository import UserRepository
from app.repositories.user_skill_repository import UserSkillRepository
from app.services.auth_service import AuthService
from app.services.cover_letter_service import CoverLetterService
from app.services.cv_service import CVService
from app.services.job_offer_service import JobOfferService
from app.services.llm_client import LLMClient
from app.services.match_analysis_service import MatchAnalysisService
from app.services.rate_limiter import RateLimiter
from app.services.skill_service import SkillService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

SessionDep = Annotated[Session, Depends(get_db)]
TokenDep = Annotated[str, Depends(oauth2_scheme)]


# ---------- Repositories ----------

def get_user_repository(db: SessionDep) -> UserRepository:
    return UserRepository(db)


def get_refresh_token_repository(db: SessionDep) -> RefreshTokenRepository:
    return RefreshTokenRepository(db)


def get_job_offer_repository(db: SessionDep) -> JobOfferRepository:
    return JobOfferRepository(db)


def get_cv_repository(db: SessionDep) -> CVRepository:
    return CVRepository(db)


def get_skill_repository(db: SessionDep) -> SkillRepository:
    return SkillRepository(db)


def get_user_skill_repository(db: SessionDep) -> UserSkillRepository:
    return UserSkillRepository(db)


def get_match_analysis_repository(db: SessionDep) -> MatchAnalysisRepository:
    return MatchAnalysisRepository(db)


def get_cover_letter_repository(db: SessionDep) -> CoverLetterRepository:
    return CoverLetterRepository(db)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]
RefreshTokenRepositoryDep = Annotated[RefreshTokenRepository, Depends(get_refresh_token_repository)]
JobOfferRepositoryDep = Annotated[JobOfferRepository, Depends(get_job_offer_repository)]
CVRepositoryDep = Annotated[CVRepository, Depends(get_cv_repository)]
SkillRepositoryDep = Annotated[SkillRepository, Depends(get_skill_repository)]
UserSkillRepositoryDep = Annotated[UserSkillRepository, Depends(get_user_skill_repository)]
MatchAnalysisRepositoryDep = Annotated[MatchAnalysisRepository, Depends(get_match_analysis_repository)]
CoverLetterRepositoryDep = Annotated[CoverLetterRepository, Depends(get_cover_letter_repository)]


# ---------- External clients ----------

def get_llm_client() -> LLMClient:
    # A separate dependency, so tests override it with a fake and never call the real API
    return LLMClient(settings.OPENAI_API_KEY)


LLMClientDep = Annotated[LLMClient, Depends(get_llm_client)]


# ---------- Rate limiting ----------

# Module level, so the counters live as long as the process and are shared by all requests
login_rate_limiter = RateLimiter(LOGIN_RATE_LIMIT, LOGIN_RATE_WINDOW_SECONDS)
cover_letter_rate_limiter = RateLimiter(COVER_LETTER_RATE_LIMIT, COVER_LETTER_RATE_WINDOW_SECONDS)


# ---------- Services ----------

def get_auth_service(
        db: SessionDep,
        users: UserRepositoryDep,
        refresh_tokens: RefreshTokenRepositoryDep
) -> AuthService:
    return AuthService(db, users, refresh_tokens)


def get_job_offer_service(
        db: SessionDep,
        job_offers: JobOfferRepositoryDep,
        skills: SkillRepositoryDep
) -> JobOfferService:
    return JobOfferService(db, job_offers, skills)


def get_cv_service(db: SessionDep, cvs: CVRepositoryDep, skills: SkillRepositoryDep) -> CVService:
    return CVService(db, cvs, skills)


def get_skill_service(
        db: SessionDep,
        skills: SkillRepositoryDep,
        user_skills: UserSkillRepositoryDep
) -> SkillService:
    return SkillService(db, skills, user_skills)


def get_match_analysis_service(
        db: SessionDep,
        analyses: MatchAnalysisRepositoryDep,
        cvs: CVRepositoryDep,
        job_offers: JobOfferRepositoryDep,
        user_skills: UserSkillRepositoryDep
) -> MatchAnalysisService:
    return MatchAnalysisService(db, analyses, cvs, job_offers, user_skills)


def get_cover_letter_service(
        db: SessionDep,
        cover_letters: CoverLetterRepositoryDep,
        analyses: MatchAnalysisRepositoryDep,
        skills: SkillRepositoryDep,
        llm: LLMClientDep
) -> CoverLetterService:
    return CoverLetterService(db, cover_letters, analyses, skills, llm)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
JobOfferServiceDep = Annotated[JobOfferService, Depends(get_job_offer_service)]
CVServiceDep = Annotated[CVService, Depends(get_cv_service)]
SkillServiceDep = Annotated[SkillService, Depends(get_skill_service)]
MatchAnalysisServiceDep = Annotated[MatchAnalysisService, Depends(get_match_analysis_service)]
CoverLetterServiceDep = Annotated[CoverLetterService, Depends(get_cover_letter_service)]


# ---------- Auth ----------

def get_current_user(token: TokenDep, users: UserRepositoryDep) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = decode_access_token(token)
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise credentials_exception

    user = users.get_by_id(user_id)
    if user is None:
        raise credentials_exception
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
