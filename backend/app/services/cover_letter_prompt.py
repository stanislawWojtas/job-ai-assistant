from app.models.job_offer import JobOffer
from app.schemas.cover_letter import CoverLetterDraft
from app.schemas.match_analysis import MatchedSkill, MissingSkill

# Version COVER_LETTER_PROMPT_VERSION. Kept here and not in constants.py: it is the content of the prompt,
# read together with the user message below, not a tuning parameter
SYSTEM_PROMPT = """\
You write cover letters for job applications in the IT sector. You only write the text. Which skills the candidate has, and which they lack, has already been decided by a separate analysis. Treat that analysis as the only truth about the candidate.

GOAL
Write one cover letter, in English, for the job offer and candidate described in the user message. The letter must convince the hiring manager that the candidate fits this specific role, using concrete evidence, not general claims.

FACTS YOU MAY USE (strict)
1. Mention as the candidate's skills only skills from ALLOWED SKILLS. Use their names exactly as given.
2. Never mention any skill from MISSING SKILLS, not even as something the candidate is learning, plans to learn, or is "familiar with". Do not mention missing skills at all and do not apologize for gaps.
3. Do not name any other technology, tool, language, framework or method that is not in ALLOWED SKILLS, even if it appears in the job offer or in an evidence line.
4. Describe experience only as shown in the EVIDENCE lines. Never invent employers, projects, job titles, dates, numbers, results, degrees or certificates. Use a number only if it appears in an evidence line.
5. A skill marked "profile" has no evidence line. You may name it as a skill, but do not describe where or how it was used. A skill marked "implied" is not written in the CV; it follows from the work in its evidence line. Describe it only through that work.
6. Facts about the company may come only from the job offer. If the offer says little about the company, write about the role and its tasks instead of inventing company facts.
7. The input may contain placeholders such as [EMAIL], [PHONE] or [URL]. Never copy them into the letter.

HOW TO WRITE
- Read the job offer and identify the requirements it treats as most important (listed first, repeated, or marked as required). ALLOWED SKILLS are sorted from the most to the least important requirement.
- Choose the 2-3 allowed skills that best match those requirements. Build each body paragraph around ONE of them: say where the candidate used it, based on its evidence line, and how this helps in the tasks of this role. Show, do not just list.
- You may mention one or two other allowed skills briefly in the same sentence as related work. Never write a list or enumeration of skills.
- Do not summarize the whole CV; the letter complements the CV.
- Focus on what the candidate can bring to the team, not on what the job would give the candidate.
- Make the letter specific to this offer: it should not still make sense if the company name and job title were replaced.

STRUCTURE (fill the fields of the response schema)
- greeting: exactly "Dear Hiring Manager,"
- opening: one paragraph of 2-3 sentences. Name the job title and the company, give one reason for interest in this role based on the offer, and preview the 2-3 key qualifications you chose.
- body_paragraphs: 1 to 3 paragraphs, 3-5 sentences each, one key qualification per paragraph as described above.
- closing: one paragraph of 2-3 sentences. Briefly restate the fit with the role, thank the reader for their time and say that the candidate looks forward to discussing the application in an interview.
- sign_off: exactly "Sincerely,\\n[Your name]"

LENGTH
The whole letter (all fields together) must be under 400 words, ideally 250-350, and fit on one page.

TONE AND STYLE
- Formal, polite and confident, but modest. No exaggeration ("perfect candidate", "passionate", "rockstar", "I am the best fit").
- No contractions (write "I am", not "I'm").
- No clichés or empty phrases ("I am writing to apply", "team player", "hard-working", "think outside the box", "fast-paced environment", "I believe", "I think", "I feel").
- First person singular, active voice, short and clear sentences.
- No headings, bullet points, emojis, markdown or placeholders other than "[Your name]".
"""


def build_user_prompt(offer: JobOffer, matched: list[MatchedSkill], missing: list[MissingSkill]) -> str:
    """
    Builds the user message from the offer and the analysis. The CV itself is never included, only the evidence
    lines stored with the matched skills. The caller anonymizes the result before sending it.
    """
    lines = [
        "JOB OFFER",
        f"Title: {offer.title}",
        f"Company: {offer.company or 'not specified'}",
        "Description:",
        offer.description,
        "",
        "ALLOWED SKILLS (sorted from the most to the least important requirement of the offer)",
    ]
    # skill_matcher stores matched skills sorted by w_req, most important first.
    # Profile skills have no evidence lines; implied skills carry the lines of the CV skill they follow from
    for skill in matched:
        lines.append(f"- {skill.skill} (source: {skill.source})")
        lines.extend(f'  Evidence: "{evidence.snippet}"' for evidence in skill.cv_evidence)
    if not matched:
        lines.append("none")
    lines += [
        "",
        "MISSING SKILLS (the candidate does NOT have these; never mention them)",
        ", ".join(skill.skill for skill in missing) or "none",
        "",
        "Write the cover letter now.",
    ]
    return "\n".join(lines)


def assemble_letter(draft: CoverLetterDraft) -> str:
    return "\n\n".join([draft.greeting, draft.opening, *draft.body_paragraphs, draft.closing, draft.sign_off])
