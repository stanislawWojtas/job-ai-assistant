from pathlib import Path

from pydantic import TypeAdapter
from sqlalchemy.orm import Session

from app.core.constants import SKILLS_SEED_PATH
from app.core.database import SessionLocal
from app.models.skill import Skill
from app.repositories.skill_repository import SkillRepository
from app.schemas.skill import SkillSeedEntry


class InvalidSkillDictionary(Exception):
    pass


def validate_skill_entries(entries: list[SkillSeedEntry]) -> None:
    # A broken dictionary would later degrade skill extraction silently, so it must fail loudly here
    seen_terms: set[str] = set()
    for entry in entries:
        for term in [entry.name, *entry.aliases]:
            if term.lower() in seen_terms:
                raise InvalidSkillDictionary(f"Duplicate name or alias '{term}' in skill '{entry.name}'")
            seen_terms.add(term.lower())

    names = {entry.name for entry in entries}
    for entry in entries:
        for implied in entry.implies:
            if implied not in names:
                raise InvalidSkillDictionary(f"Skill '{entry.name}' implies unknown skill '{implied}'")


def load_skill_entries(path: Path) -> list[SkillSeedEntry]:
    entries = TypeAdapter(list[SkillSeedEntry]).validate_json(path.read_bytes())
    validate_skill_entries(entries)
    return entries


def seed_skills(db: Session) -> None:
    """
    Creates or updates dictionary skills by name. Removing an entry from the file does not delete
    the skill from the database, because it may be used in user profiles.
    """
    skills = SkillRepository(db)
    for entry in load_skill_entries(SKILLS_SEED_PATH):
        skill = skills.get_by_name(entry.name)
        if skill is None:
            skills.add(Skill(
                name=entry.name,
                category=entry.category,
                aliases=entry.aliases,
                implies=entry.implies
            ))
        else:
            skill.category = entry.category
            skill.aliases = entry.aliases
            skill.implies = entry.implies
    db.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        seed_skills(session)
