import uuid
from collections.abc import Generator

import pytest

from app.api.deps import get_llm_client
from app.core.constants import COVER_LETTER_PROMPT_VERSION, COVER_LETTER_RATE_LIMIT
from app.main import app
from app.models.cv import CVDocument
from app.models.job_offer import JobOffer
from app.schemas.cover_letter import CoverLetterDraft
from app.services.cover_letter_prompt import SYSTEM_PROMPT
from app.services.llm_client import LLMClient, LLMRequestFailed, LLMResult
from tests.test_analyses import (
    CV_CONTENT,
    CV_SKILLS,
    OFFER_DESCRIPTION,
    OFFER_SKILLS,
    create_analysis,
    create_cv,
    create_offer,
    evidence,
    pair,  # fixture: CV and offer of the worked example
    set_profile,
    update_row,
)

FAKE_MODEL = "fake-model"
FAKE_INPUT_TOKENS = 650
FAKE_OUTPUT_TOKENS = 450
# Mentions only skills matched in the worked example; PostgreSQL implies SQL, which must not be reported
DRAFT = CoverLetterDraft(
    greeting="Dear Hiring Manager,",
    opening="I am applying for the Python Developer role.",
    body_paragraphs=[
        "I built web services in FastAPI.",
        "I keep data in PostgreSQL and deploy services with Docker.",
    ],
    closing="Thank you for your time.",
    sign_off="Sincerely,\n[Your name]",
)
LETTER = (
    "Dear Hiring Manager,\n\n"
    "I am applying for the Python Developer role.\n\n"
    "I built web services in FastAPI.\n\n"
    "I keep data in PostgreSQL and deploy services with Docker.\n\n"
    "Thank you for your time.\n\n"
    "Sincerely,\n[Your name]"
)
# User message built from the worked example of tests/test_analyses.py
WORKED_EXAMPLE_PROMPT = """\
JOB OFFER
Title: Python Developer
Company: not specified
Description:
Requirements
- Python and FastAPI
- PostgreSQL
Responsibilities
- Deploy services with Docker
Nice to have
- Kubernetes

ALLOWED SKILLS (sorted from the most to the least important requirement of the offer)
- FastAPI (source: cv)
  Evidence: "Built web services in FastAPI"
- PostgreSQL (source: cv)
  Evidence: "Skills: PostgreSQL"
- Python (source: implied)
  Evidence: "Built web services in FastAPI"
- Docker (source: profile)

MISSING SKILLS (the candidate does NOT have these; never mention them)
Kubernetes

Write the cover letter now."""


class FakeLLMClient(LLMClient):
    """
    Stands in for the real client: records the prompts and returns DRAFT, or raises the error set in a test
    """

    def __init__(self):
        super().__init__(api_key=None)
        self.draft = DRAFT
        self.error: Exception | None = None
        self.prompts: list[tuple[str, str]] = []

    def generate(self, system_prompt, user_prompt, schema):
        self.prompts.append((system_prompt, user_prompt))
        if self.error is not None:
            raise self.error
        return LLMResult(
            parsed=self.draft,
            model=FAKE_MODEL,
            input_tokens=FAKE_INPUT_TOKENS,
            output_tokens=FAKE_OUTPUT_TOKENS
        )


@pytest.fixture(autouse=True)
def fake_llm() -> Generator[FakeLLMClient, None, None]:
    """
    Every test of this module gets the fake, so none of them calls the real API, even with a key in .env
    """
    fake = FakeLLMClient()
    app.dependency_overrides[get_llm_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_llm_client, None)


@pytest.fixture
def analysis(client, auth_headers, pair) -> dict:
    return create_analysis(client, auth_headers, pair)


def generate(client, headers, analysis_id: str):
    return client.post("/cover-letters", json={"match_analysis_id": analysis_id}, headers=headers)


def create_letter(client, headers, analysis_id: str) -> dict:
    response = generate(client, headers, analysis_id)
    assert response.status_code == 201
    return response.json()


def edit(client, headers, letter_id: str, content: str):
    return client.patch(f"/cover-letters/{letter_id}", json={"content": content}, headers=headers)


def user_prompt(fake: FakeLLMClient) -> str:
    return fake.prompts[-1][1]


class TestCoverLettersAuth:
    @pytest.mark.parametrize("method, path, kwargs", [
        ("post", "/cover-letters", {"json": {"match_analysis_id": str(uuid.uuid4())}}),
        ("get", "/cover-letters", {}),
        ("get", f"/cover-letters/{uuid.uuid4()}", {}),
        ("patch", f"/cover-letters/{uuid.uuid4()}", {"json": {"content": "New text"}}),
        ("delete", f"/cover-letters/{uuid.uuid4()}", {}),
    ])
    def test_requires_token(self, client, fake_llm, method, path, kwargs):
        assert client.request(method.upper(), path, **kwargs).status_code == 401
        assert fake_llm.prompts == []


class TestCoverLetterLifecycle:
    def test_generate_saves_and_returns_letter(self, client, registered_user, auth_headers, analysis, fake_llm):
        created = create_letter(client, auth_headers, analysis["id"])

        assert created["user_id"] == registered_user["id"]
        assert created["match_analysis_id"] == analysis["id"]
        assert created["content"] == LETTER
        assert created["unsupported_skills"] == []
        assert (created["model"], created["prompt_version"]) == (FAKE_MODEL, COVER_LETTER_PROMPT_VERSION)
        assert (created["input_tokens"], created["output_tokens"]) == (FAKE_INPUT_TOKENS, FAKE_OUTPUT_TOKENS)
        assert created["updated_at"] is None
        assert len(fake_llm.prompts) == 1

        detail = client.get(f"/cover-letters/{created['id']}", headers=auth_headers)
        assert detail.status_code == 200
        assert detail.json() == created
        assert client.get("/cover-letters", headers=auth_headers).json() == [created]

    def test_delete(self, client, auth_headers, analysis):
        created = create_letter(client, auth_headers, analysis["id"])
        url = f"/cover-letters/{created['id']}"

        assert client.delete(url, headers=auth_headers).status_code == 204
        assert client.get(url, headers=auth_headers).status_code == 404
        assert client.get("/cover-letters", headers=auth_headers).json() == []

    def test_generating_again_adds_new_letter(self, client, auth_headers, analysis):
        first = create_letter(client, auth_headers, analysis["id"])
        second = create_letter(client, auth_headers, analysis["id"])

        listed = client.get("/cover-letters", headers=auth_headers).json()
        assert [letter["id"] for letter in listed] == [second["id"], first["id"]]

    def test_list_filters_by_analysis(self, client, auth_headers, pair, analysis):
        other_analysis = create_analysis(client, auth_headers, pair)
        letter = create_letter(client, auth_headers, analysis["id"])
        create_letter(client, auth_headers, other_analysis["id"])

        params = {"match_analysis_id": analysis["id"]}
        listed = client.get("/cover-letters", params=params, headers=auth_headers).json()
        assert [item["id"] for item in listed] == [letter["id"]]

    def test_deleting_analysis_deletes_its_letters(self, client, auth_headers, analysis):
        created = create_letter(client, auth_headers, analysis["id"])

        assert client.delete(f"/analyses/{analysis['id']}", headers=auth_headers).status_code == 204
        assert client.get(f"/cover-letters/{created['id']}", headers=auth_headers).status_code == 404


class TestCoverLetterPrompt:
    def test_prompt_of_worked_example(self, client, auth_headers, analysis, fake_llm):
        create_letter(client, auth_headers, analysis["id"])

        system_prompt, prompt = fake_llm.prompts[-1]
        assert system_prompt == SYSTEM_PROMPT
        # Every allowed skill with its evidence, the profile skill without evidence, the missing skill as forbidden
        assert prompt == WORKED_EXAMPLE_PROMPT

    def test_prompt_does_not_contain_raw_cv(self, client, db, auth_headers, pair, fake_llm):
        update_row(db, CVDocument, pair["cv_id"], content=CV_CONTENT + "\nHobbies: sailing and chess")
        analysis = create_analysis(client, auth_headers, pair)

        create_letter(client, auth_headers, analysis["id"])

        prompt = user_prompt(fake_llm)
        assert "sailing" not in prompt
        assert "Experience" not in prompt

    def test_personal_data_is_anonymized(self, client, db, auth_headers, pair, fake_llm):
        contact_line = "Jan, jan.kowalski@example.com, +48 600 700 800, github.com/jkowalski, APIs in FastAPI"
        cv_skills = [{**CV_SKILLS[0], "evidence": evidence("other", contact_line)}, *CV_SKILLS[1:]]
        update_row(db, CVDocument, pair["cv_id"], extracted_skills=cv_skills)
        update_row(db, JobOffer, pair["offer_id"], description=OFFER_DESCRIPTION + "\nApply: hr@example.com")
        analysis = create_analysis(client, auth_headers, pair)

        create_letter(client, auth_headers, analysis["id"])

        prompt = user_prompt(fake_llm)
        assert 'Evidence: "Jan, [EMAIL], [PHONE], [URL], APIs in FastAPI"' in prompt
        assert "Apply: [EMAIL]" in prompt
        for personal_data in ["jan.kowalski@example.com", "600 700 800", "github.com", "hr@example.com"]:
            assert personal_data not in prompt

    def test_analysis_without_matched_skills_still_generates(self, client, db, auth_headers, pair, fake_llm):
        update_row(db, CVDocument, pair["cv_id"], extracted_skills=[])
        set_profile(client, auth_headers, [])
        analysis = create_analysis(client, auth_headers, pair)

        assert generate(client, auth_headers, analysis["id"]).status_code == 201
        assert "(sorted from the most to the least important requirement of the offer)\nnone\n" in user_prompt(fake_llm)


class TestCoverLetterCheck:
    def test_implied_skills_of_the_letter_are_not_reported(self, client, auth_headers, analysis):
        # PostgreSQL in the letter implies SQL, which the analysis did not match
        created = create_letter(client, auth_headers, analysis["id"])

        assert "PostgreSQL" in created["content"]
        assert created["unsupported_skills"] == []

    def test_unsupported_skills_are_reported_and_letter_saved(self, client, auth_headers, analysis, fake_llm):
        # Kubernetes is a missing skill; Redis was not even required by the offer
        fake_llm.draft = DRAFT.model_copy(update={"body_paragraphs": ["I also run Kubernetes clusters with Redis."]})

        created = create_letter(client, auth_headers, analysis["id"])

        assert created["unsupported_skills"] == ["Kubernetes", "Redis"]
        assert client.get(f"/cover-letters/{created['id']}", headers=auth_headers).json() == created

    def test_skill_only_in_offer_title_is_not_reported(self, client, db, auth_headers, pair, fake_llm):
        # Kubernetes is a missing skill; naming the role is not a claim, but using it elsewhere still is
        update_row(db, JobOffer, pair["offer_id"], title="Python Developer (Kubernetes)")
        analysis = create_analysis(client, auth_headers, pair)
        opening = "I am applying for the Python developer (Kubernetes) role."
        fake_llm.draft = DRAFT.model_copy(update={"opening": opening})

        created = create_letter(client, auth_headers, analysis["id"])
        assert created["unsupported_skills"] == []

        edited = edit(client, auth_headers, created["id"], f"{opening}\n\nI also run Kubernetes clusters.")
        assert edited.json()["unsupported_skills"] == ["Kubernetes"]


class TestCoverLetterEdit:
    def test_edit_changes_content_without_llm(self, client, auth_headers, analysis, fake_llm):
        created = create_letter(client, auth_headers, analysis["id"])
        new_content = "Dear Hiring Manager,\n\nI built web services in FastAPI.\n\nSincerely,\nJan"

        response = edit(client, auth_headers, created["id"], new_content)

        assert response.status_code == 200
        edited = response.json()
        assert edited["content"] == new_content
        assert edited["updated_at"] is not None
        assert (edited["model"], edited["created_at"]) == (created["model"], created["created_at"])
        assert len(fake_llm.prompts) == 1
        assert client.get(f"/cover-letters/{created['id']}", headers=auth_headers).json() == edited

    def test_edit_recomputes_check(self, client, auth_headers, analysis):
        created = create_letter(client, auth_headers, analysis["id"])

        with_gap = edit(client, auth_headers, created["id"], "I built web services in FastAPI and Kubernetes.")
        assert with_gap.json()["unsupported_skills"] == ["Kubernetes"]

        fixed = edit(client, auth_headers, created["id"], "I built web services in FastAPI.")
        assert fixed.json()["unsupported_skills"] == []


class TestCoverLetterLLMErrors:
    def test_llm_error_returns_502_and_saves_nothing(self, client, auth_headers, analysis, fake_llm):
        fake_llm.error = LLMRequestFailed()

        assert generate(client, auth_headers, analysis["id"]).status_code == 502
        assert client.get("/cover-letters", headers=auth_headers).json() == []

    def test_missing_api_key_returns_503_and_saves_nothing(self, client, auth_headers, analysis):
        # The real client: without a key it fails before any request is sent
        app.dependency_overrides[get_llm_client] = lambda: LLMClient(api_key=None)

        assert generate(client, auth_headers, analysis["id"]).status_code == 503
        assert client.get("/cover-letters", headers=auth_headers).json() == []


class TestCoverLetterRateLimit:
    def test_generating_over_the_limit_returns_429(self, client, auth_headers, analysis, fake_llm):
        for _ in range(COVER_LETTER_RATE_LIMIT):
            create_letter(client, auth_headers, analysis["id"])

        assert generate(client, auth_headers, analysis["id"]).status_code == 429
        assert len(fake_llm.prompts) == COVER_LETTER_RATE_LIMIT

    def test_limit_is_per_user(self, client, db, auth_headers, other_auth_headers, analysis, fake_llm):
        for _ in range(COVER_LETTER_RATE_LIMIT):
            create_letter(client, auth_headers, analysis["id"])

        cv_id = create_cv(client, other_auth_headers)
        offer_id = create_offer(client, other_auth_headers)
        update_row(db, CVDocument, cv_id, extracted_skills=CV_SKILLS)
        update_row(db, JobOffer, offer_id, extracted_skills=OFFER_SKILLS)
        other_analysis = create_analysis(client, other_auth_headers, {"cv_id": cv_id, "offer_id": offer_id})
        assert generate(client, other_auth_headers, other_analysis["id"]).status_code == 201


class TestCoverLetterIsolation:
    def test_other_users_analysis_returns_404(self, client, auth_headers, other_auth_headers, analysis, fake_llm):
        response = generate(client, other_auth_headers, analysis["id"])

        assert response.status_code == 404
        assert response.json() == generate(client, other_auth_headers, str(uuid.uuid4())).json()
        assert fake_llm.prompts == []
        assert client.get("/cover-letters", headers=other_auth_headers).json() == []

    def test_other_user_gets_404_for_letter(self, client, auth_headers, other_auth_headers, analysis):
        created = create_letter(client, auth_headers, analysis["id"])
        url = f"/cover-letters/{created['id']}"

        assert client.get(url, headers=other_auth_headers).status_code == 404
        assert edit(client, other_auth_headers, created["id"], "Stolen text").status_code == 404
        assert client.delete(url, headers=other_auth_headers).status_code == 404
        assert client.get("/cover-letters", headers=other_auth_headers).json() == []
        params = {"match_analysis_id": analysis["id"]}
        assert client.get("/cover-letters", params=params, headers=other_auth_headers).json() == []

        assert client.get(url, headers=auth_headers).json() == created

    def test_nonexistent_letter_returns_404(self, client, auth_headers):
        letter_id = str(uuid.uuid4())

        assert client.get(f"/cover-letters/{letter_id}", headers=auth_headers).status_code == 404
        assert edit(client, auth_headers, letter_id, "New text").status_code == 404
        assert client.delete(f"/cover-letters/{letter_id}", headers=auth_headers).status_code == 404


class TestCoverLetterValidation:
    @pytest.mark.parametrize("payload", [{}, {"match_analysis_id": "not-a-uuid"}])
    def test_invalid_create_payload(self, client, auth_headers, fake_llm, payload):
        assert client.post("/cover-letters", json=payload, headers=auth_headers).status_code == 422
        assert fake_llm.prompts == []

    @pytest.mark.parametrize("payload", [{}, {"content": ""}, {"content": None}])
    def test_invalid_update_payload(self, client, auth_headers, payload):
        url = f"/cover-letters/{uuid.uuid4()}"
        assert client.patch(url, json=payload, headers=auth_headers).status_code == 422

    @pytest.mark.parametrize("method, kwargs", [("GET", {}), ("PATCH", {"json": {"content": "New text"}}), ("DELETE", {})])
    def test_invalid_uuid_in_path(self, client, auth_headers, method, kwargs):
        response = client.request(method, "/cover-letters/not-a-uuid", headers=auth_headers, **kwargs)
        assert response.status_code == 422

    def test_invalid_filter_uuid(self, client, auth_headers):
        params = {"match_analysis_id": "not-a-uuid"}
        assert client.get("/cover-letters", params=params, headers=auth_headers).status_code == 422
