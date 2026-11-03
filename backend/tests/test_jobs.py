import uuid

import pytest

from app.core.constants import EMBEDDING_DIM
from app.models.job_offer import JobOffer
from app.services.text_embedder import embed_text

JOB_PAYLOAD = {"title": "Junior Python Developer", "description": "Python, FastAPI, PostgreSQL, Docker"}
# Differs from what the extractor finds in JOB_PAYLOAD, so a recomputation would be visible
STORED_SKILLS = [{
    "skill": "Rust",
    "weight": 2.0,
    "inferred": False,
    "evidence": [{"section": "requirements", "snippet": "Stored by the test"}],
}]


def create_job(client, headers, **overrides) -> dict:
    response = client.post("/jobs", json={**JOB_PAYLOAD, **overrides}, headers=headers)
    assert response.status_code == 201
    return response.json()


def skill_names(job: dict) -> set[str]:
    return {skill["skill"] for skill in job["extracted_skills"]}


class TestJobsAuth:
    payload = JOB_PAYLOAD

    def test_job_is_assigned_to_logged_in_user(self, client, registered_user, auth_headers):
        response = client.post("/jobs", json=self.payload, headers=auth_headers)
        assert response.status_code == 201
        assert response.json()["user_id"] == registered_user["id"]

    def test_company_is_saved_and_returned(self, client, auth_headers):
        response = client.post("/jobs", json={**self.payload, "company": "Acme"}, headers=auth_headers)
        assert response.status_code == 201
        assert response.json()["company"] == "Acme"

    def test_company_is_optional(self, client, auth_headers):
        response = client.post("/jobs", json=self.payload, headers=auth_headers)
        assert response.status_code == 201
        assert response.json()["company"] is None

    @pytest.mark.parametrize("method, path, kwargs", [
        ("post", "/jobs", {"json": JOB_PAYLOAD}),
        ("get", "/jobs", {}),
        ("get", f"/jobs/{uuid.uuid4()}", {}),
        ("patch", f"/jobs/{uuid.uuid4()}", {"json": {"title": "New title"}}),
        ("delete", f"/jobs/{uuid.uuid4()}", {}),
    ])
    def test_requires_token(self, client, method, path, kwargs):
        assert client.request(method.upper(), path, **kwargs).status_code == 401


class TestJobLifecycle:
    def test_full_lifecycle(self, client, auth_headers):
        created = create_job(client, auth_headers, company="Acme")
        job_url = f"/jobs/{created['id']}"

        listed = client.get("/jobs", headers=auth_headers).json()
        assert [item["id"] for item in listed] == [created["id"]]

        detail = client.get(job_url, headers=auth_headers)
        assert detail.status_code == 200
        assert detail.json() == created

        patched = client.patch(job_url, json={"title": "Mid Python Developer"}, headers=auth_headers)
        assert patched.status_code == 200
        assert patched.json()["title"] == "Mid Python Developer"
        assert patched.json()["company"] == "Acme"
        assert patched.json()["description"] == JOB_PAYLOAD["description"]

        assert client.delete(job_url, headers=auth_headers).status_code == 204
        assert client.get(job_url, headers=auth_headers).status_code == 404
        assert client.get("/jobs", headers=auth_headers).json() == []

    def test_list_is_summary_and_newest_first(self, client, auth_headers):
        first = create_job(client, auth_headers, title="First offer")
        second = create_job(client, auth_headers, title="Second offer")

        listed = client.get("/jobs", headers=auth_headers).json()
        assert [item["id"] for item in listed] == [second["id"], first["id"]]
        assert set(listed[0]) == {"id", "title", "company", "created_at"}

    def test_patch_company_to_null_clears_it(self, client, auth_headers):
        job = create_job(client, auth_headers, company="Acme")
        response = client.patch(f"/jobs/{job['id']}", json={"company": None}, headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["company"] is None

    def test_nonexistent_job_returns_404(self, client, auth_headers):
        url = f"/jobs/{uuid.uuid4()}"
        assert client.get(url, headers=auth_headers).status_code == 404
        assert client.patch(url, json={"title": "New title"}, headers=auth_headers).status_code == 404
        assert client.delete(url, headers=auth_headers).status_code == 404


class TestJobSkillExtraction:
    def test_create_returns_skills_with_weight_and_evidence(self, client, auth_headers):
        description = "Requirements\n- Spring Boot and SQL\nNice to have\n- Docker\nBenefits\n- Kubernetes training"
        job = create_job(client, auth_headers, description=description)
        skills = {skill["skill"]: skill for skill in job["extracted_skills"]}

        assert skills["Spring Boot"] == {
            "skill": "Spring Boot",
            "weight": 2.0,
            "inferred": False,
            "evidence": [{"section": "requirements", "snippet": "Spring Boot and SQL"}],
        }
        assert skills["Docker"]["weight"] == 1.0
        assert set(skills) == {"Spring Boot", "SQL", "Docker"}

    def test_description_edit_recomputes_skills(self, client, auth_headers):
        job = create_job(client, auth_headers)
        new_description = "Requirements\nKotlin and Apache Kafka"

        patched = client.patch(f"/jobs/{job['id']}", json={"description": new_description}, headers=auth_headers).json()

        assert skill_names(patched) == {"Kotlin", "Apache Kafka"}
        assert client.get(f"/jobs/{job['id']}", headers=auth_headers).json() == patched

    def test_offer_without_known_skills_has_empty_list(self, client, auth_headers):
        job = create_job(client, auth_headers, description="Friendly team looking for a new colleague.")
        assert job["extracted_skills"] == []


class TestJobDerivedDataReset:
    @pytest.fixture
    def job_with_skills(self, client, db, auth_headers) -> dict:
        job = create_job(client, auth_headers)
        row = db.get(JobOffer, uuid.UUID(job["id"]))
        row.extracted_skills = STORED_SKILLS
        row.embedding = [0.1] * EMBEDDING_DIM
        db.commit()
        return job

    def test_description_change_recomputes_skills_and_embedding(self, client, db, auth_headers, job_with_skills):
        new_description = "Java, Spring Boot, Kafka, Kubernetes"
        response = client.patch(
            f"/jobs/{job_with_skills['id']}",
            json={"description": new_description},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert skill_names(response.json()) == {"Java", "Spring Boot", "Apache Kafka", "Kubernetes"}

        db.expire_all()
        row = db.get(JobOffer, uuid.UUID(job_with_skills["id"]))
        assert {skill["skill"] for skill in row.extracted_skills} == {"Java", "Spring Boot", "Apache Kafka", "Kubernetes"}
        assert row.embedding == pytest.approx(embed_text(new_description))

    def test_embedding_is_stored_and_follows_description_only(self, client, db, auth_headers):
        job = create_job(client, auth_headers)
        job_url = f"/jobs/{job['id']}"
        assert "embedding" not in job

        def stored_embedding() -> list[float]:
            db.expire_all()
            return db.get(JobOffer, uuid.UUID(job["id"])).embedding

        created = stored_embedding()
        assert len(created) == EMBEDDING_DIM

        client.patch(job_url, json={"title": "New title"}, headers=auth_headers)
        assert stored_embedding() == created

        client.patch(job_url, json={"description": "Java, Spring Boot, Kafka, Kubernetes"}, headers=auth_headers)
        assert stored_embedding() != created

    def test_title_change_keeps_skills(self, client, auth_headers, job_with_skills):
        response = client.patch(f"/jobs/{job_with_skills['id']}", json={"title": "New title"}, headers=auth_headers)
        assert response.json()["extracted_skills"] == STORED_SKILLS

    def test_same_description_keeps_skills(self, client, auth_headers, job_with_skills):
        response = client.patch(
            f"/jobs/{job_with_skills['id']}",
            json={"description": JOB_PAYLOAD["description"]},
            headers=auth_headers,
        )
        assert response.json()["extracted_skills"] == STORED_SKILLS


class TestJobIsolation:
    def test_other_user_gets_404_everywhere(self, client, auth_headers, other_auth_headers):
        job = create_job(client, auth_headers)
        url = f"/jobs/{job['id']}"

        assert client.get(url, headers=other_auth_headers).status_code == 404
        assert client.patch(url, json={"title": "Hacked title"}, headers=other_auth_headers).status_code == 404
        assert client.delete(url, headers=other_auth_headers).status_code == 404
        assert client.get("/jobs", headers=other_auth_headers).json() == []

        owner_view = client.get(url, headers=auth_headers)
        assert owner_view.status_code == 200
        assert owner_view.json()["title"] == JOB_PAYLOAD["title"]


class TestJobValidation:
    @pytest.mark.parametrize("payload", [
        {**JOB_PAYLOAD, "title": ""},
        {**JOB_PAYLOAD, "title": "ab"},
        {**JOB_PAYLOAD, "description": "too short"},
        {"title": JOB_PAYLOAD["title"]},
    ])
    def test_invalid_create_payload(self, client, auth_headers, payload):
        assert client.post("/jobs", json=payload, headers=auth_headers).status_code == 422

    @pytest.mark.parametrize("payload", [
        {"title": ""},
        {"title": None},
        {"description": None},
        {"description": "too short"},
        {"company": "x" * 101},
    ])
    def test_invalid_patch_payload(self, client, auth_headers, payload):
        job = create_job(client, auth_headers)
        assert client.patch(f"/jobs/{job['id']}", json=payload, headers=auth_headers).status_code == 422

    @pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
    def test_invalid_uuid_in_path(self, client, auth_headers, method):
        kwargs = {"json": {"title": "New title"}} if method == "PATCH" else {}
        assert client.request(method, "/jobs/not-a-uuid", headers=auth_headers, **kwargs).status_code == 422
