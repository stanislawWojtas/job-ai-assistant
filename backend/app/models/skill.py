from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base


class Skill(Base):
    __tablename__="skills"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    # Synonyms, e.g. "JS" for "JavaScript", "k8s" for "Kubernetes"
    aliases: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default="[]")

    # Names of directly implied skills, e.g. "JavaScript" for "TypeScript"; used by the skill extractor
    implies: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default="[]")

    # e.g. "language", "framework", "database", "tool"
    category: Mapped[str | None] = mapped_column(String(50), nullable=True)

    user_skills: Mapped[list["UserSkill"]] = relationship("UserSkill", back_populates="skill", cascade="all, delete-orphan")
