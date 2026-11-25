import re
import uuid

from sqlalchemy.orm import Session

from app.core.constants import COVER_LETTER_PROMPT_VERSION
from app.models.cover_letter import CoverLetter
from app.repositories.cover_letter_repository import CoverLetterRepository
from app.repositories.match_analysis_repository import MatchAnalysisRepository
from app.repositories.skill_repository import SkillRepository
from app.schemas.cover_letter import CoverLetterCreate, CoverLetterDraft, CoverLetterUpdate
from app.schemas.match_analysis import MatchedSkill, MissingSkill
from app.services.anonymizer import anonymize
from app.services.cover_letter_prompt import SYSTEM_PROMPT, assemble_letter, build_user_prompt
from app.services.llm_client import LLMClient
from app.services.match_analysis_service import MatchAnalysisNotFound
from app.services.skill_extractor import extract_skills


class CoverLetterNotFound(Exception):
    pass


class CoverLetterService:
    def __init__(
            self,
            db: Session,
            cover_letters: CoverLetterRepository,
            analyses: MatchAnalysisRepository,
            skills: SkillRepository,
            llm: LLMClient
    ):
        self.db = db
        self.cover_letters = cover_letters
        self.analyses = analyses
        self.skills = skills
        self.llm = llm

    def generate_cover_letter(self, user_id: uuid.UUID, payload: CoverLetterCreate) -> CoverLetter:
        """
        The LLM only writes the text from the analysis; the skill extractor then checks it. Nothing is saved
        when the LLM fails. Raises MatchAnalysisNotFound, LLMNotConfigured or LLMRequestFailed.
        """
        analysis = self.analyses.get_for_user(payload.match_analysis_id, user_id)
        if analysis is None:
            raise MatchAnalysisNotFound

        user_prompt = build_user_prompt(
            analysis.offer,
            [MatchedSkill.model_validate(skill) for skill in analysis.matched_skills],
            [MissingSkill.model_validate(skill) for skill in analysis.missing_skills]
        )
        result = self.llm.generate(SYSTEM_PROMPT, anonymize(user_prompt), CoverLetterDraft)

        content = assemble_letter(result.parsed)
        letter = CoverLetter(
            user_id=user_id,
            match_analysis_id=analysis.id,
            content=content,
            unsupported_skills=self._unsupported_skills(content, analysis.offer.title, analysis.matched_skills),
            model=result.model,
            prompt_version=COVER_LETTER_PROMPT_VERSION,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens
        )
        self.cover_letters.add(letter)
        self.db.commit()
        self.db.refresh(letter)
        return letter

    def list_cover_letters(self, user_id: uuid.UUID, match_analysis_id: uuid.UUID | None) -> list[CoverLetter]:
        return self.cover_letters.list_for_user(user_id, match_analysis_id)

    def get_cover_letter(self, letter_id: uuid.UUID, user_id: uuid.UUID) -> CoverLetter:
        letter = self.cover_letters.get_for_user(letter_id, user_id)
        if letter is None:
            raise CoverLetterNotFound
        return letter

    def update_cover_letter(self, letter_id: uuid.UUID, user_id: uuid.UUID, payload: CoverLetterUpdate) -> CoverLetter:
        """
        Saves the user's text without calling the LLM. The check runs again, so the warning describes the new text.
        """
        letter = self.get_cover_letter(letter_id, user_id)
        letter.content = payload.content
        letter.unsupported_skills = self._unsupported_skills(
            payload.content,
            letter.match_analysis.offer.title,
            letter.match_analysis.matched_skills
        )
        self.db.commit()
        self.db.refresh(letter)
        return letter

    def delete_cover_letter(self, letter_id: uuid.UUID, user_id: uuid.UUID) -> None:
        letter = self.get_cover_letter(letter_id, user_id)
        self.cover_letters.delete(letter)
        self.db.commit()

    def _unsupported_skills(self, content: str, offer_title: str, matched_skills: list[dict]) -> list[str]:
        """
        Skills written in the letter that the analysis did not match. The offer title is removed first: the letter
        names the role, and a technology in the title ("Python & Angular") is not a claim about the candidate.
        The CV mode drops no line for its section (in the offer mode "benefits" lines get weight 0 and vanish),
        and implied skills are skipped because the letter does not write them.
        """
        text = re.sub(re.escape(offer_title), "", content, flags=re.IGNORECASE)
        extracted = extract_skills(text, "cv", self.skills.list_all())
        written = {skill.skill for skill in extracted if not skill.inferred}
        allowed = {skill["skill"] for skill in matched_skills}
        return sorted(written - allowed)
