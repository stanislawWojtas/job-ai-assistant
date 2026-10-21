import uuid

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UserSkill(Base):
    __tablename__="user_skills"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(column="users.id"),
        primary_key=True,
    )

    user: Mapped["User"] = relationship("User", back_populates="user_skills")

    skill_id: Mapped[int] = mapped_column(
        ForeignKey(column="skills.id"),
        primary_key=True,
    )

    skill: Mapped["Skill"] = relationship("Skill", back_populates="user_skills")