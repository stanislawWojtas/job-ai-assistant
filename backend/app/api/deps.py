from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.job_offer_repository import JobOfferRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.job_offer_service import JobOfferService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

SessionDep = Annotated[Session, Depends(get_db)]
TokenDep = Annotated[str, Depends(oauth2_scheme)]


# ---------- Repositories ----------

def get_user_repository(db: SessionDep) -> UserRepository:
    return UserRepository(db)


def get_job_offer_repository(db: SessionDep) -> JobOfferRepository:
    return JobOfferRepository(db)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]
JobOfferRepositoryDep = Annotated[JobOfferRepository, Depends(get_job_offer_repository)]


# ---------- Services ----------

def get_auth_service(db: SessionDep, users: UserRepositoryDep) -> AuthService:
    return AuthService(db, users)


def get_job_offer_service(db: SessionDep, job_offers: JobOfferRepositoryDep) -> JobOfferService:
    return JobOfferService(db, job_offers)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
JobOfferServiceDep = Annotated[JobOfferService, Depends(get_job_offer_service)]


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
