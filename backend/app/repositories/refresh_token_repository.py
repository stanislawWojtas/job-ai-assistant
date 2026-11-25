from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.refresh_token import RefreshToken


class RefreshTokenRepository:
    """
    Data access for refresh tokens. Never commits - transaction control belongs to the service layer
    """

    def __init__(self, db: Session):
        self.db = db

    def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        # Row lock, so two concurrent refreshes with the same token can't both rotate it
        return self.db.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
        )

    def add(self, refresh_token: RefreshToken) -> RefreshToken:
        self.db.add(refresh_token)
        self.db.flush()
        return refresh_token

    def delete(self, refresh_token: RefreshToken) -> None:
        self.db.delete(refresh_token)
        self.db.flush()
