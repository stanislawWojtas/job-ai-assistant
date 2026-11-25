import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.cover_letter import CoverLetter


class CoverLetterRepository:
    """
    Data access for cover letters. Never commits - transaction control belongs to the service layer.
    Every read is scoped by user_id in the query itself to prevent IDOR.
    """

    def __init__(self, db: Session):
        self.db = db

    def add(self, letter: CoverLetter) -> CoverLetter:
        self.db.add(letter)
        self.db.flush()
        return letter

    def get_for_user(self, letter_id: uuid.UUID, user_id: uuid.UUID) -> CoverLetter | None:
        return self.db.scalar(
            select(CoverLetter).where(CoverLetter.id == letter_id, CoverLetter.user_id == user_id)
        )

    def list_for_user(self, user_id: uuid.UUID, match_analysis_id: uuid.UUID | None) -> list[CoverLetter]:
        query = (
            select(CoverLetter)
            .where(CoverLetter.user_id == user_id)
            .order_by(CoverLetter.created_at.desc(), CoverLetter.id)
        )
        if match_analysis_id is not None:
            query = query.where(CoverLetter.match_analysis_id == match_analysis_id)
        return list(self.db.scalars(query))

    def delete(self, letter: CoverLetter) -> None:
        self.db.delete(letter)
        self.db.flush()
