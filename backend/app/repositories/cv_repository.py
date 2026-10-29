import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, load_only

from app.models.cv import CVDocument


class CVRepository:
    """
    Data access for CV documents. Never commits - transaction control belongs to the service layer.
    Every read is scoped by user_id in the query itself to prevent IDOR.
    """

    def __init__(self, db: Session):
        self.db = db

    def add(self, cv: CVDocument) -> CVDocument:
        self.db.add(cv)
        self.db.flush()
        return cv

    def get_for_user(self, cv_id: uuid.UUID, user_id: uuid.UUID) -> CVDocument | None:
        return self.db.scalar(
            select(CVDocument).where(CVDocument.id == cv_id, CVDocument.user_id == user_id)
        )

    def list_for_user(self, user_id: uuid.UUID) -> list[CVDocument]:
        return list(self.db.scalars(
            select(CVDocument)
            # List view needs only summary fields; skip heavy text and embedding columns
            .options(load_only(CVDocument.id, CVDocument.name, CVDocument.created_at))
            .where(CVDocument.user_id == user_id)
            .order_by(CVDocument.created_at.desc(), CVDocument.id)
        ))

    def delete(self, cv: CVDocument) -> None:
        # ORM delete (not bulk DELETE) so relationship cascades remove dependent match analyses
        self.db.delete(cv)
        self.db.flush()
