import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import generate_refresh_token, hash_password, hash_refresh_token, verify_password
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate


class EmailAlreadyRegistered(Exception):
    pass


class InvalidRefreshToken(Exception):
    pass


class AuthService:
    def __init__(self, db: Session, users: UserRepository, refresh_tokens: RefreshTokenRepository):
        self.db = db
        self.users = users
        self.refresh_tokens = refresh_tokens

    def register_user(self, payload: UserCreate) -> User:
        email = payload.email.lower()
        if self.users.get_by_email(email) is not None:
            raise EmailAlreadyRegistered

        user = User(email=email, password_hash=hash_password(payload.password))
        try:
            self.users.add(user)
            self.db.commit()
        except IntegrityError:
            # Concurrent registration with the same email
            self.db.rollback()
            raise EmailAlreadyRegistered
        self.db.refresh(user)
        return user

    def authenticate_user(self, email: str, password: str) -> User | None:
        """
        Returns None both for unknown email and wrong password to prevent user enumeration
        """
        user = self.users.get_by_email(email.lower())
        if user is None or not verify_password(password, user.password_hash):
            return None
        return user

    def issue_refresh_token(self, user_id: uuid.UUID) -> str:
        token = self._add_refresh_token(user_id)
        self.db.commit()
        return token

    def rotate_refresh_token(self, token: str) -> tuple[uuid.UUID, str]:
        """
        Exchanges a valid refresh token for a new one; the old one stops working at once.
        Returns the user id and the new token
        """
        stored = self.refresh_tokens.get_by_hash(hash_refresh_token(token))
        if stored is None or stored.expires_at <= datetime.now(timezone.utc):
            self.db.rollback()
            raise InvalidRefreshToken

        user_id = stored.user_id
        self.refresh_tokens.delete(stored)
        new_token = self._add_refresh_token(user_id)
        self.db.commit()
        return user_id, new_token

    def revoke_refresh_token(self, token: str) -> None:
        stored = self.refresh_tokens.get_by_hash(hash_refresh_token(token))
        if stored is not None:
            self.refresh_tokens.delete(stored)
        self.db.commit()

    def _add_refresh_token(self, user_id: uuid.UUID) -> str:
        token = generate_refresh_token()
        self.refresh_tokens.add(RefreshToken(
            user_id=user_id,
            token_hash=hash_refresh_token(token),
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        ))
        return token
