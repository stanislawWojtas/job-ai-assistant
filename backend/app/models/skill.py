from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String

from app.core.database import Base


class Skill(Base):
    __tablename__="skills"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)

    user_skills: Mapped[list["UserSkill"]] = relationship("UserSkill", back_populates="skill", cascade="all, delete-orphan")