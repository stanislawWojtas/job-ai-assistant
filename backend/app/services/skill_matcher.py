from typing import NamedTuple

from app.core.constants import PROFILE_ONLY_MATCH_STRENGTH
from app.schemas.extracted_skill import ExtractedSkill
from app.schemas.match_analysis import MatchedSkill, MissingSkill


class SkillMatch(NamedTuple):
    score: float
    matched: list[MatchedSkill]
    missing: list[MissingSkill]


def match_skills(
        requirements: list[ExtractedSkill],
        cv_skills: list[ExtractedSkill],
        profile: set[str]
) -> SkillMatch:
    """
    Weighted coverage of the offer requirements R by the candidate skills C = CV ∪ profile:
    score = Σ w_req(r) · m(r) / Σ w_req(r). Missing skills are exactly R - C, so the result is deterministic.
    The requirements must not be empty.
    """
    cv_by_name = {skill.skill: skill for skill in cv_skills}
    matched = []
    missing = []
    for requirement in sorted(requirements, key=lambda skill: (-skill.weight, skill.skill)):
        cv_skill = cv_by_name.get(requirement.skill)
        in_profile = requirement.skill in profile
        if cv_skill is None and not in_profile:
            missing.append(MissingSkill(
                skill=requirement.skill,
                w_req=requirement.weight,
                offer_evidence=requirement.evidence
            ))
        else:
            matched.append(_matched_skill(requirement, cv_skill, in_profile))

    total_weight = sum(requirement.weight for requirement in requirements)
    covered_weight = sum(skill.w_req * skill.match_strength for skill in matched)
    return SkillMatch(covered_weight / total_weight, matched, missing)


def _matched_skill(requirement: ExtractedSkill, cv_skill: ExtractedSkill | None, in_profile: bool) -> MatchedSkill:
    profile_strength = PROFILE_ONLY_MATCH_STRENGTH if in_profile else 0.0
    # The stronger source decides. Only an inferred skill from the skill list (0.8 * 0.6) is weaker than the profile
    if cv_skill is not None and cv_skill.weight >= profile_strength:
        return MatchedSkill(
            skill=requirement.skill,
            w_req=requirement.weight,
            offer_evidence=requirement.evidence,
            match_strength=cv_skill.weight,
            source="implied" if cv_skill.inferred else "cv",
            cv_evidence=cv_skill.evidence
        )
    return MatchedSkill(
        skill=requirement.skill,
        w_req=requirement.weight,
        offer_evidence=requirement.evidence,
        match_strength=profile_strength,
        source="profile",
        cv_evidence=[]
    )
