import uuid

from sqlalchemy.orm import Session

from app.models.skill import Skill
from app.repositories.skill_repository import SkillRepository
from app.repositories.user_skill_repository import UserSkillRepository


class UnknownSkillIds(Exception):
    def __init__(self, missing_ids: list[int]):
        super().__init__(f"Unknown skill ids: {missing_ids}")
        self.missing_ids = missing_ids


class SkillService:
    def __init__(self, db: Session, skills: SkillRepository, user_skills: UserSkillRepository):
        self.db = db
        self.skills = skills
        self.user_skills = user_skills

    def list_skills(self) -> list[Skill]:
        return self.skills.list_all()

    def get_user_skills(self, user_id: uuid.UUID) -> list[Skill]:
        return self.user_skills.list_skills_for_user(user_id)

    def set_user_skills(self, user_id: uuid.UUID, skill_ids: list[int]) -> list[Skill]:
        unique_ids = list(dict.fromkeys(skill_ids))
        known_ids = {skill.id for skill in self.skills.get_by_ids(unique_ids)}
        missing_ids = [skill_id for skill_id in unique_ids if skill_id not in known_ids]
        if missing_ids:
            raise UnknownSkillIds(missing_ids)

        self.user_skills.replace_for_user(user_id, unique_ids)
        self.db.commit()
        return self.user_skills.list_skills_for_user(user_id)
