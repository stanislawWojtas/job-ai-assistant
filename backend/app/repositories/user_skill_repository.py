import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.skill import Skill
from app.models.user import User
from app.models.user_skill import UserSkill


class UserSkillRepository:
    """
    Data access for user skill profiles. Never commits - transaction control belongs to the service layer.
    Every read is scoped by user_id in the query itself to prevent IDOR.
    """

    def __init__(self, db: Session):
        self.db = db

    def list_skills_for_user(self, user_id: uuid.UUID) -> list[Skill]:
        return list(self.db.scalars(
            select(Skill)
            .join(UserSkill, UserSkill.skill_id == Skill.id)
            .where(UserSkill.user_id == user_id)
            .order_by(Skill.name)
        ))

    def replace_for_user(self, user_id: uuid.UUID, skill_ids: list[int]) -> None:
        # Serializes replacements per user: DELETE can't see rows inserted by a concurrent uncommitted PUT,
        # which would leave a union of both requests or a duplicate key error
        self.db.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))
        self.db.execute(delete(UserSkill).where(UserSkill.user_id == user_id))
        self.db.add_all([UserSkill(user_id=user_id, skill_id=skill_id) for skill_id in skill_ids])
        self.db.flush()
