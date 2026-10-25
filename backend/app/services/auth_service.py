from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate


class EmailAlreadyRegistered(Exception):
    pass


class AuthService:
    def __init__(self, db: Session, users: UserRepository):
        self.db = db
        self.users = users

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
