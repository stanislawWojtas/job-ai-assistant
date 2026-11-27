import re
from functools import lru_cache
from typing import Literal, NamedTuple

import spacy
from spacy.language import Language
from spacy.matcher import PhraseMatcher
from spacy.tokens import Doc
from spacy.util import compile_infix_regex, filter_spans

from app.core.constants import (
    BULLET_CHARS,
    CASE_SENSITIVE_MAX_LENGTH,
    CASE_SENSITIVE_TERMS,
    CV_SECTION_WEIGHTS,
    DEFAULT_SECTION,
    INFERRED_SKILL_FACTOR,
    MAX_EVIDENCE_PER_SKILL,
    MAX_HEADING_WORDS,
    MAX_SNIPPET_LENGTH,
    NON_BREAKING_HYPHEN,
    OFFER_OPTIONAL_PHRASES,
    OFFER_OPTIONAL_WEIGHT,
    OFFER_REQUIRED_PHRASES,
    OFFER_REQUIRED_WEIGHT,
    OFFER_SECTION_WEIGHTS,
    SECTION_KEYWORDS,
    SKILL_TOKEN_INFIX,
    SPACY_EXCLUDED_COMPONENTS,
    SPACY_MODEL_NAME,
    WEIGHT_DECIMALS,
)
from app.models.skill import Skill
from app.schemas.extracted_skill import ExtractedSkill, SkillEvidence


class TextLine(NamedTuple):
    section: str
    text: str


class Occurrence(NamedTuple):
    weight: float
    evidence: SkillEvidence


@lru_cache(maxsize=1)
def load_nlp() -> Language:
    nlp = spacy.load(SPACY_MODEL_NAME, exclude=SPACY_EXCLUDED_COMPONENTS)
    infixes = [*nlp.Defaults.infixes, SKILL_TOKEN_INFIX]
    nlp.tokenizer.infix_finditer = compile_infix_regex(infixes).finditer
    return nlp


def extract_skills(text: str, kind: Literal["cv", "offer"], skills: list[Skill]) -> list[ExtractedSkill]:
    """
    Finds dictionary skills written explicitly in the text. It never guesses from interpretation;
    the only addition is the implies relation of the dictionary, used for CVs only.
    """
    text = text.replace(NON_BREAKING_HYPHEN, "-")
    nlp = load_nlp()
    matchers = _build_matchers(nlp, skills)
    lines = _split_into_lines(text, kind)

    occurrences: dict[str, list[Occurrence]] = {}
    for line, doc in zip(lines, nlp.pipe(line.text for line in lines)):
        occurrence = Occurrence(
            weight=_line_weight(line, kind),
            evidence=SkillEvidence(section=line.section, snippet=line.text[:MAX_SNIPPET_LENGTH])
        )
        for name in _match_skill_names(doc, matchers):
            occurrences.setdefault(name, []).append(occurrence)

    found = {name: _build_skill(name, skill_occurrences) for name, skill_occurrences in occurrences.items()}
    if kind == "cv":
        _add_inferred_skills(found, skills)

    # A skill mentioned only in the benefits of an offer has weight 0.0 and is not a requirement
    result = [skill for skill in found.values() if skill.weight > 0]
    return sorted(result, key=lambda skill: (-skill.weight, skill.skill))


def _split_into_lines(text: str, kind: Literal["cv", "offer"]) -> list[TextLine]:
    section = DEFAULT_SECTION[kind]
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip().lstrip(BULLET_CHARS).strip()
        if not line:
            continue
        label, _, content = line.partition(":")
        heading = _heading_section(label, kind)
        # A label with content, as in "Technologies: Python" inside a project or "Portfolio: github.com/..."
        # among contact details, describes only its own line. Only a heading without content starts a section
        if heading and not content.strip():
            section = heading
        # Heading lines are matched too, so a line wrongly taken for a heading ("Docker experience")
        # does not lose the skill
        lines.append(TextLine(heading or section, line))
    return lines


def _heading_section(candidate: str, kind: Literal["cv", "offer"]) -> str | None:
    if len(candidate.split()) > MAX_HEADING_WORDS or "," in candidate or any(char.isdigit() for char in candidate):
        return None
    for section, keywords in SECTION_KEYWORDS[kind].items():
        if _contains_phrase(candidate, keywords):
            return section
    return None


def _contains_phrase(text: str, phrases: list[str]) -> bool:
    lowered = text.lower()
    # Whole words only, so that "praca" does not match "współpraca"
    return any(re.search(rf"\b{re.escape(phrase)}\b", lowered) for phrase in phrases)


def _build_matchers(nlp: Language, skills: list[Skill]) -> list[PhraseMatcher]:
    any_case = PhraseMatcher(nlp.vocab, attr="LOWER")
    exact_case = PhraseMatcher(nlp.vocab, attr="ORTH")
    for skill in skills:
        terms = [skill.name, *skill.aliases]
        any_case.add(skill.name, [nlp.make_doc(term) for term in terms if not _is_case_sensitive(term)])
        exact_case.add(skill.name, [nlp.make_doc(term) for term in terms if _is_case_sensitive(term)])
    return [any_case, exact_case]


def _is_case_sensitive(term: str) -> bool:
    return len(term) <= CASE_SENSITIVE_MAX_LENGTH or term in CASE_SENSITIVE_TERMS


def _match_skill_names(doc: Doc, matchers: list[PhraseMatcher]) -> list[str]:
    spans = [span for matcher in matchers for span in matcher(doc, as_spans=True)]
    # dict.fromkeys keeps the text order and gives one piece of evidence per skill in a line
    return list(dict.fromkeys(span.label_ for span in filter_spans(spans)))


def _line_weight(line: TextLine, kind: Literal["cv", "offer"]) -> float:
    if kind == "cv":
        return CV_SECTION_WEIGHTS[line.section]
    if _contains_phrase(line.text, OFFER_OPTIONAL_PHRASES):
        return OFFER_OPTIONAL_WEIGHT
    if _contains_phrase(line.text, OFFER_REQUIRED_PHRASES):
        return OFFER_REQUIRED_WEIGHT
    return OFFER_SECTION_WEIGHTS[line.section]


def _build_skill(name: str, occurrences: list[Occurrence]) -> ExtractedSkill:
    strongest_first = sorted(occurrences, key=lambda occurrence: occurrence.weight, reverse=True)
    return ExtractedSkill(
        skill=name,
        weight=strongest_first[0].weight,
        inferred=False,
        evidence=[occurrence.evidence for occurrence in strongest_first[:MAX_EVIDENCE_PER_SKILL]]
    )


def _add_inferred_skills(found: dict[str, ExtractedSkill], skills: list[Skill]) -> None:
    implies = {skill.name: skill.implies for skill in skills}

    inferred: dict[str, ExtractedSkill] = {}
    for source in found.values():
        # The factor applies once per source, however long the chain of implies is
        weight = round(INFERRED_SKILL_FACTOR * source.weight, WEIGHT_DECIMALS)
        for name in _implied_names(source.skill, implies):
            if name not in inferred or weight > inferred[name].weight:
                inferred[name] = ExtractedSkill(skill=name, weight=weight, inferred=True, evidence=source.evidence)

    for name, skill in inferred.items():
        if name in found:
            found[name].weight = max(found[name].weight, skill.weight)
        else:
            found[name] = skill


def _implied_names(source: str, implies: dict[str, list[str]]) -> list[str]:
    # The visited set protects against cycles in the dictionary
    visited = {source}
    implied = []
    pending = list(implies.get(source, []))
    while pending:
        name = pending.pop()
        if name not in visited:
            visited.add(name)
            implied.append(name)
            pending.extend(implies.get(name, []))
    return implied
