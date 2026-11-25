import uuid

import pytest
from sqlalchemy import select

from app.core.constants import SKILL_SCORE_WEIGHT
from app.models.cv import CVDocument
from app.models.job_offer import JobOffer

# Worked example: the CV, the offer and the profile used to compute the scores by hand
CV_CONTENT = "Experience\n- Built web services in FastAPI\nSkills: PostgreSQL"
OFFER_DESCRIPTION = (
    "Requirements\n- Python and FastAPI\n- PostgreSQL\n"
    "Responsibilities\n- Deploy services with Docker\n"
    "Nice to have\n- Kubernetes"
)
PROFILE = ["Docker", "PostgreSQL", "Git"]


def evidence(section: str, snippet: str) -> list[dict]:
    return [{"section": section, "snippet": snippet}]


FASTAPI_LINE = evidence("experience", "Built web services in FastAPI")
POSTGRESQL_LINE = evidence("skills", "Skills: PostgreSQL")
# Extractor output for CV_CONTENT and OFFER_DESCRIPTION, stored directly so the tests don't depend on its rules
CV_SKILLS = [
    {"skill": "FastAPI", "weight": 1.0, "inferred": False, "evidence": FASTAPI_LINE},
    {"skill": "Python", "weight": 0.8, "inferred": True, "evidence": FASTAPI_LINE},
    {"skill": "PostgreSQL", "weight": 0.6, "inferred": False, "evidence": POSTGRESQL_LINE},
    {"skill": "SQL", "weight": 0.48, "inferred": True, "evidence": POSTGRESQL_LINE},
]
OFFER_SKILLS = [
    {"skill": "FastAPI", "weight": 2.0, "inferred": False, "evidence": evidence("requirements", "Python and FastAPI")},
    {"skill": "PostgreSQL", "weight": 2.0, "inferred": False, "evidence": evidence("requirements", "PostgreSQL")},
    {"skill": "Python", "weight": 2.0, "inferred": False, "evidence": evidence("requirements", "Python and FastAPI")},
    {
        "skill": "Docker",
        "weight": 1.5,
        "inferred": False,
        "evidence": evidence("responsibilities", "Deploy services with Docker"),
    },
    {"skill": "Kubernetes", "weight": 1.0, "inferred": False, "evidence": evidence("nice_to_have", "Kubernetes")},
]
SUMMARY_FIELDS = {"id", "cv_id", "offer_id", "score_semantic", "score_skill", "score_final", "method_version", "created_at"}


def offer_evidence(name: str) -> list[dict]:
    return next(skill["evidence"] for skill in OFFER_SKILLS if skill["skill"] == name)


def create_cv(client, headers, content: str = CV_CONTENT) -> str:
    response = client.post("/cvs", json={"name": "Backend CV", "content": content}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def create_offer(client, headers, description: str = OFFER_DESCRIPTION) -> str:
    response = client.post("/jobs", json={"title": "Python Developer", "description": description}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def update_row(db, model, row_id: str, **values) -> None:
    row = db.get(model, uuid.UUID(row_id))
    for field, value in values.items():
        setattr(row, field, value)
    db.commit()


def set_profile(client, headers, names: list[str]) -> None:
    ids_by_name = {skill["name"]: skill["id"] for skill in client.get("/skills", headers=headers).json()}
    response = client.put("/me/skills", json={"skill_ids": [ids_by_name[name] for name in names]}, headers=headers)
    assert response.status_code == 200


def analyze(client, headers, cv_id: str, offer_id: str):
    return client.post("/analyses", json={"cv_id": cv_id, "offer_id": offer_id}, headers=headers)


def create_analysis(client, headers, pair: dict) -> dict:
    response = analyze(client, headers, pair["cv_id"], pair["offer_id"])
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def pair(client, db, auth_headers) -> dict:
    """
    CV and offer of the logged-in user with the skills of the worked example, and the example profile
    """
    cv_id = create_cv(client, auth_headers)
    offer_id = create_offer(client, auth_headers)
    update_row(db, CVDocument, cv_id, extracted_skills=CV_SKILLS)
    update_row(db, JobOffer, offer_id, extracted_skills=OFFER_SKILLS)
    set_profile(client, auth_headers, PROFILE)
    return {"cv_id": cv_id, "offer_id": offer_id}


class TestAnalysesAuth:
    @pytest.mark.parametrize("method, path, kwargs", [
        ("post", "/analyses", {"json": {"cv_id": str(uuid.uuid4()), "offer_id": str(uuid.uuid4())}}),
        ("get", "/analyses", {}),
        ("get", f"/analyses/{uuid.uuid4()}", {}),
        ("delete", f"/analyses/{uuid.uuid4()}", {}),
    ])
    def test_requires_token(self, client, method, path, kwargs):
        assert client.request(method.upper(), path, **kwargs).status_code == 401


class TestAnalysisLifecycle:
    def test_full_lifecycle(self, client, registered_user, auth_headers, pair):
        created = create_analysis(client, auth_headers, pair)
        assert created["user_id"] == registered_user["id"]
        assert (created["cv_id"], created["offer_id"]) == (pair["cv_id"], pair["offer_id"])
        assert created["method_version"] == "v1"
        url = f"/analyses/{created['id']}"

        listed = client.get("/analyses", headers=auth_headers).json()
        assert [item["id"] for item in listed] == [created["id"]]

        detail = client.get(url, headers=auth_headers)
        assert detail.status_code == 200
        assert detail.json() == created

        assert client.delete(url, headers=auth_headers).status_code == 204
        assert client.get(url, headers=auth_headers).status_code == 404
        assert client.get("/analyses", headers=auth_headers).json() == []

    def test_list_is_summary_and_newest_first(self, client, auth_headers, pair):
        # Analyzing the same pair again adds a new analysis
        first = create_analysis(client, auth_headers, pair)
        second = create_analysis(client, auth_headers, pair)

        listed = client.get("/analyses", headers=auth_headers).json()
        assert [item["id"] for item in listed] == [second["id"], first["id"]]
        assert set(listed[0]) == SUMMARY_FIELDS

    def test_list_filters_by_cv_and_offer(self, client, auth_headers, pair):
        other_cv_id = create_cv(client, auth_headers)
        other_offer_id = create_offer(client, auth_headers)
        both = create_analysis(client, auth_headers, pair)["id"]
        same_offer = create_analysis(client, auth_headers, {**pair, "cv_id": other_cv_id})["id"]
        same_cv = create_analysis(client, auth_headers, {**pair, "offer_id": other_offer_id})["id"]

        def listed_ids(**params) -> set[str]:
            return {item["id"] for item in client.get("/analyses", params=params, headers=auth_headers).json()}

        assert listed_ids(cv_id=pair["cv_id"]) == {both, same_cv}
        assert listed_ids(offer_id=pair["offer_id"]) == {both, same_offer}
        assert listed_ids(cv_id=pair["cv_id"], offer_id=pair["offer_id"]) == {both}

    def test_analysis_is_snapshot(self, client, auth_headers, pair):
        created = create_analysis(client, auth_headers, pair)
        new_content = "Experience\n- Built mobile apps in Kotlin and Swift for a large bank"
        patched = client.patch(f"/cvs/{pair['cv_id']}", json={"content": new_content}, headers=auth_headers)
        assert patched.status_code == 200

        assert client.get(f"/analyses/{created['id']}", headers=auth_headers).json() == created

    def test_nonexistent_analysis_returns_404(self, client, auth_headers):
        url = f"/analyses/{uuid.uuid4()}"
        assert client.get(url, headers=auth_headers).status_code == 404
        assert client.delete(url, headers=auth_headers).status_code == 404

    @pytest.mark.parametrize("resource, key", [("cvs", "cv_id"), ("jobs", "offer_id")])
    def test_deleting_cv_or_offer_deletes_its_analyses(self, client, auth_headers, pair, resource, key):
        created = create_analysis(client, auth_headers, pair)
        assert client.delete(f"/{resource}/{pair[key]}", headers=auth_headers).status_code == 204
        assert client.get(f"/analyses/{created['id']}", headers=auth_headers).status_code == 404


class TestSkillScore:
    def test_worked_example(self, client, auth_headers, pair):
        analysis = create_analysis(client, auth_headers, pair)

        # (2.0·1.0 + 2.0·0.6 + 2.0·0.8 + 1.5·0.5 + 1.0·0) / (2.0 + 2.0 + 2.0 + 1.5 + 1.0) = 5.55 / 8.5
        assert analysis["score_skill"] == pytest.approx(5.55 / 8.5)
        assert analysis["matched_skills"] == [
            {
                "skill": "FastAPI",
                "w_req": 2.0,
                "offer_evidence": offer_evidence("FastAPI"),
                "match_strength": 1.0,
                "source": "cv",
                "cv_evidence": FASTAPI_LINE,
            },
            {
                "skill": "PostgreSQL",
                "w_req": 2.0,
                "offer_evidence": offer_evidence("PostgreSQL"),
                "match_strength": 0.6,
                "source": "cv",
                "cv_evidence": POSTGRESQL_LINE,
            },
            {
                "skill": "Python",
                "w_req": 2.0,
                "offer_evidence": offer_evidence("Python"),
                "match_strength": 0.8,
                "source": "implied",
                "cv_evidence": FASTAPI_LINE,
            },
            {
                "skill": "Docker",
                "w_req": 1.5,
                "offer_evidence": offer_evidence("Docker"),
                "match_strength": 0.5,
                "source": "profile",
                "cv_evidence": [],
            },
        ]
        assert analysis["missing_skills"] == [
            {"skill": "Kubernetes", "w_req": 1.0, "offer_evidence": offer_evidence("Kubernetes")},
        ]

    def test_profile_only_and_implied_are_hints_not_missing(self, client, auth_headers, pair):
        analysis = create_analysis(client, auth_headers, pair)

        hints = {skill["skill"]: skill["source"] for skill in analysis["matched_skills"] if skill["source"] != "cv"}
        assert hints == {"Python": "implied", "Docker": "profile"}
        assert [skill["skill"] for skill in analysis["missing_skills"]] == ["Kubernetes"]

    def test_explicit_cv_skill_is_not_hint_even_in_profile(self, client, auth_headers, pair):
        analysis = create_analysis(client, auth_headers, pair)

        postgresql = next(skill for skill in analysis["matched_skills"] if skill["skill"] == "PostgreSQL")
        assert (postgresql["source"], postgresql["match_strength"]) == ("cv", 0.6)

    @pytest.mark.parametrize("profile, strength, source, cv_evidence", [
        ([], 0.48, "implied", POSTGRESQL_LINE),
        (["SQL"], 0.5, "profile", []),
    ])
    def test_stronger_source_decides(self, client, db, auth_headers, pair, profile, strength, source, cv_evidence):
        # SQL is inferred from the skill list with 0.8 · 0.6 = 0.48, which is weaker than the profile
        sql_requirement = {"skill": "SQL", "weight": 2.0, "inferred": False, "evidence": evidence("requirements", "SQL")}
        update_row(db, JobOffer, pair["offer_id"], extracted_skills=[sql_requirement])
        set_profile(client, auth_headers, profile)

        analysis = create_analysis(client, auth_headers, pair)

        [sql] = analysis["matched_skills"]
        assert (sql["match_strength"], sql["source"], sql["cv_evidence"]) == (strength, source, cv_evidence)
        assert analysis["score_skill"] == pytest.approx(strength)

    def test_no_candidate_skills_gives_zero(self, client, db, auth_headers, pair):
        update_row(db, CVDocument, pair["cv_id"], extracted_skills=[])
        set_profile(client, auth_headers, [])

        analysis = create_analysis(client, auth_headers, pair)

        assert analysis["score_skill"] == 0
        assert analysis["matched_skills"] == []
        assert [skill["skill"] for skill in analysis["missing_skills"]] == [
            "FastAPI",
            "PostgreSQL",
            "Python",
            "Docker",
            "Kubernetes",
        ]


class TestSemanticScore:
    def test_semantic_score_comes_from_database(self, client, db, auth_headers, pair):
        analysis = create_analysis(client, auth_headers, pair)

        stored_similarity = db.scalar(
            select(1 - CVDocument.embedding.cosine_distance(JobOffer.embedding))
            .select_from(CVDocument)
            .join(JobOffer, JobOffer.id == uuid.UUID(pair["offer_id"]))
            .where(CVDocument.id == uuid.UUID(pair["cv_id"]))
        )
        assert analysis["score_semantic"] == pytest.approx(stored_similarity)
        assert -1 <= analysis["score_semantic"] <= 1

    def test_final_score_follows_formula(self, client, auth_headers, pair):
        analysis = create_analysis(client, auth_headers, pair)

        expected = SKILL_SCORE_WEIGHT * analysis["score_skill"] + (1 - SKILL_SCORE_WEIGHT) * analysis["score_semantic"]
        assert analysis["score_final"] == pytest.approx(expected)


class TestAnalysisErrors:
    def test_offer_without_skills_returns_422(self, client, auth_headers, pair):
        offer_id = create_offer(client, auth_headers, description="Friendly team looking for a new colleague.")

        assert analyze(client, auth_headers, pair["cv_id"], offer_id).status_code == 422
        assert client.get("/analyses", headers=auth_headers).json() == []

    @pytest.mark.parametrize("model, key, field", [
        (CVDocument, "cv_id", "embedding"),
        (JobOffer, "offer_id", "embedding"),
        (CVDocument, "cv_id", "extracted_skills"),
        (JobOffer, "offer_id", "extracted_skills"),
    ])
    def test_document_without_derived_data_returns_422(self, client, db, auth_headers, pair, model, key, field):
        # Like rows saved before skill extraction and embeddings were added
        update_row(db, model, pair[key], **{field: None})

        assert analyze(client, auth_headers, pair["cv_id"], pair["offer_id"]).status_code == 422
        assert client.get("/analyses", headers=auth_headers).json() == []


class TestAnalysisIsolation:
    def test_other_users_cv_returns_404(self, client, auth_headers, other_auth_headers, pair):
        foreign_cv_id = create_cv(client, other_auth_headers)

        response = analyze(client, auth_headers, foreign_cv_id, pair["offer_id"])
        assert response.status_code == 404
        assert response.json() == analyze(client, auth_headers, str(uuid.uuid4()), pair["offer_id"]).json()

    def test_other_users_offer_returns_404(self, client, auth_headers, other_auth_headers, pair):
        foreign_offer_id = create_offer(client, other_auth_headers)

        response = analyze(client, auth_headers, pair["cv_id"], foreign_offer_id)
        assert response.status_code == 404
        assert response.json() == analyze(client, auth_headers, pair["cv_id"], str(uuid.uuid4())).json()

    def test_other_user_gets_404_for_analysis(self, client, auth_headers, other_auth_headers, pair):
        created = create_analysis(client, auth_headers, pair)
        url = f"/analyses/{created['id']}"

        assert client.get(url, headers=other_auth_headers).status_code == 404
        assert client.delete(url, headers=other_auth_headers).status_code == 404
        assert client.get("/analyses", headers=other_auth_headers).json() == []
        assert client.get("/analyses", params={"cv_id": pair["cv_id"]}, headers=other_auth_headers).json() == []

        assert client.get(url, headers=auth_headers).status_code == 200


class TestAnalysisValidation:
    @pytest.mark.parametrize("payload", [
        {},
        {"cv_id": str(uuid.uuid4())},
        {"offer_id": str(uuid.uuid4())},
        {"cv_id": "not-a-uuid", "offer_id": str(uuid.uuid4())},
    ])
    def test_invalid_create_payload(self, client, auth_headers, payload):
        assert client.post("/analyses", json=payload, headers=auth_headers).status_code == 422

    @pytest.mark.parametrize("method", ["GET", "DELETE"])
    def test_invalid_uuid_in_path(self, client, auth_headers, method):
        assert client.request(method, "/analyses/not-a-uuid", headers=auth_headers).status_code == 422

    @pytest.mark.parametrize("param", ["cv_id", "offer_id"])
    def test_invalid_filter_uuid(self, client, auth_headers, param):
        assert client.get("/analyses", params={param: "not-a-uuid"}, headers=auth_headers).status_code == 422
