import uuid

from sqlalchemy.orm import Session

from app.models.cv import CVDocument
from app.repositories.cv_repository import CVRepository
from app.repositories.skill_repository import SkillRepository
from app.schemas.cv import CVDocumentCreate, CVDocumentUpdate
from app.services.pdf_text_extractor import extract_text_from_pdf
from app.services.skill_extractor import extract_skills
from app.services.text_embedder import embed_text


class CVNotFound(Exception):
    pass


class CVService:
    def __init__(self, db: Session, cvs: CVRepository, skills: SkillRepository):
        self.db = db
        self.cvs = cvs
        self.skills = skills

    def create_cv(self, user_id: uuid.UUID, payload: CVDocumentCreate) -> CVDocument:
        return self._create(user_id, payload.name, payload.content)

    def create_cv_from_pdf(self, user_id: uuid.UUID, name: str, pdf_data: bytes) -> CVDocument:
        """
        Raises PDFExtractionError subclasses when the file can't be turned into text
        """
        return self._create(user_id, name, extract_text_from_pdf(pdf_data))

    def list_cvs(self, user_id: uuid.UUID) -> list[CVDocument]:
        return self.cvs.list_for_user(user_id)

    def get_cv(self, cv_id: uuid.UUID, user_id: uuid.UUID) -> CVDocument:
        cv = self.cvs.get_for_user(cv_id, user_id)
        if cv is None:
            raise CVNotFound
        return cv

    def update_cv(self, cv_id: uuid.UUID, user_id: uuid.UUID, payload: CVDocumentUpdate) -> CVDocument:
        cv = self.get_cv(cv_id, user_id)
        changes = payload.model_dump(exclude_unset=True)

        if "content" in changes and changes["content"] != cv.content:
            # Derived data no longer matches the text.
            cv.embedding = embed_text(changes["content"])
            cv.extracted_skills = self._extract_skills(changes["content"])

        for field, value in changes.items():
            setattr(cv, field, value)

        self.db.commit()
        self.db.refresh(cv)
        return cv

    def delete_cv(self, cv_id: uuid.UUID, user_id: uuid.UUID) -> None:
        cv = self.get_cv(cv_id, user_id)
        self.cvs.delete(cv)
        self.db.commit()

    def _create(self, user_id: uuid.UUID, name: str, content: str) -> CVDocument:
        cv = CVDocument(
            name=name,
            content=content,
            user_id=user_id,
            embedding=embed_text(content),
            extracted_skills=self._extract_skills(content)
        )
        self.cvs.add(cv)
        self.db.commit()
        self.db.refresh(cv)
        return cv

    def _extract_skills(self, content: str) -> list[dict]:
        extracted = extract_skills(content, "cv", self.skills.list_all())
        return [skill.model_dump() for skill in extracted]
