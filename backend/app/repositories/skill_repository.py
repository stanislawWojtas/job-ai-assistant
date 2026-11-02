from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.skill import Skill


class SkillRepository:
    """
    Data access for the skill dictionary. Never commits - transaction control belongs to the service layer.
    """

    def __init__(self, db: Session):
        self.db = db

    def add(self, skill: Skill) -> Skill:
        self.db.add(skill)
        self.db.flush()
        return skill

    def list_all(self) -> list[Skill]:
        return list(self.db.scalars(select(Skill).order_by(Skill.name)))

    def get_by_name(self, name: str) -> Skill | None:
        return self.db.scalar(select(Skill).where(Skill.name == name))

    def get_by_ids(self, skill_ids: list[int]) -> list[Skill]:
        return list(self.db.scalars(select(Skill).where(Skill.id.in_(skill_ids))))
