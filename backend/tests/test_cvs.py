import uuid

import pytest
from sqlalchemy import select

from app.core.constants import EMBEDDING_DIM
from app.models.cv import CVDocument
from app.models.job_offer import JobOffer
from app.services.pdf_text_extractor import MAX_PDF_SIZE_BYTES, _normalize
from app.services.text_embedder import embed_text
from tests.pdf_factory import make_pdf, make_positioned_pdf

CV_CONTENT = "Jan Kowalski - Python Developer. Skills: Python, FastAPI, PostgreSQL, Docker, Git."
CV_PAYLOAD = {"name": "Backend CV", "content": CV_CONTENT}
PDF_LINES = ["Jan Kowalski", "Python Developer", "Skills: Python, FastAPI, PostgreSQL, Docker, Git"]
# Differs from what the extractor finds in CV_CONTENT, so a recomputation would be visible
STORED_SKILLS = [{
    "skill": "Rust",
    "weight": 1.0,
    "inferred": False,
    "evidence": [{"section": "experience", "snippet": "Stored by the test"}],
}]


def create_cv(client, headers, **overrides) -> dict:
    response = client.post("/cvs", json={**CV_PAYLOAD, **overrides}, headers=headers)
    assert response.status_code == 201
    return response.json()


def skill_names(cv: dict) -> set[str]:
    return {skill["skill"] for skill in cv["extracted_skills"]}


def upload(client, headers, data: bytes, name: str = "PDF CV", filename: str = "cv.pdf",
           content_type: str = "application/pdf"):
    return client.post(
        "/cvs/upload",
        data={"name": name},
        files={"file": (filename, data, content_type)},
        headers=headers,
    )


# ---------- CRUD ----------

class TestCVLifecycle:
    def test_full_lifecycle(self, client, registered_user, auth_headers):
        created = create_cv(client, auth_headers)
        assert created["user_id"] == registered_user["id"]
        assert created["content"] == CV_CONTENT
        assert skill_names(created) >= {"Python", "FastAPI", "PostgreSQL", "Docker", "Git"}
        cv_url = f"/cvs/{created['id']}"

        listed = client.get("/cvs", headers=auth_headers).json()
        assert [item["id"] for item in listed] == [created["id"]]

        detail = client.get(cv_url, headers=auth_headers)
        assert detail.status_code == 200
        assert detail.json() == created

        patched = client.patch(cv_url, json={"name": "Renamed CV"}, headers=auth_headers)
        assert patched.status_code == 200
        assert patched.json()["name"] == "Renamed CV"
        assert patched.json()["content"] == CV_CONTENT

        assert client.delete(cv_url, headers=auth_headers).status_code == 204
        assert client.get(cv_url, headers=auth_headers).status_code == 404
        assert client.get("/cvs", headers=auth_headers).json() == []

    def test_list_is_summary_and_newest_first(self, client, auth_headers):
        first = create_cv(client, auth_headers, name="First")
        second = create_cv(client, auth_headers, name="Second")

        listed = client.get("/cvs", headers=auth_headers).json()
        assert [item["id"] for item in listed] == [second["id"], first["id"]]
        assert set(listed[0]) == {"id", "name", "created_at"}

    def test_patch_content(self, client, auth_headers):
        cv = create_cv(client, auth_headers)
        new_content = CV_CONTENT + " Also: Kubernetes, Terraform."
        response = client.patch(f"/cvs/{cv['id']}", json={"content": new_content}, headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["content"] == new_content
        assert response.json()["name"] == CV_PAYLOAD["name"]

    def test_patch_empty_body_changes_nothing(self, client, auth_headers):
        cv = create_cv(client, auth_headers)
        response = client.patch(f"/cvs/{cv['id']}", json={}, headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == cv

    def test_nonexistent_cv_returns_404(self, client, auth_headers):
        url = f"/cvs/{uuid.uuid4()}"
        assert client.get(url, headers=auth_headers).status_code == 404
        assert client.patch(url, json={"name": "X"}, headers=auth_headers).status_code == 404
        assert client.delete(url, headers=auth_headers).status_code == 404


class TestCVSkillExtraction:
    def test_create_returns_skills_with_weight_and_evidence(self, client, auth_headers):
        content = "Experience\n- Built REST services in Spring Boot and PostgreSQL\nSkills: Docker, Spring Boot"
        cv = create_cv(client, auth_headers, content=content)
        skills = {skill["skill"]: skill for skill in cv["extracted_skills"]}

        assert skills["Spring Boot"] == {
            "skill": "Spring Boot",
            "weight": 1.0,
            "inferred": False,
            "evidence": [
                {"section": "experience", "snippet": "Built REST services in Spring Boot and PostgreSQL"},
                {"section": "skills", "snippet": "Skills: Docker, Spring Boot"},
            ],
        }
        assert skills["Docker"]["weight"] == 0.6
        assert skills["Java"]["inferred"] is True
        assert skills["Java"]["weight"] == 0.8

    def test_content_edit_recomputes_skills(self, client, auth_headers):
        cv = create_cv(client, auth_headers)
        new_content = "Experience\nBuilt data pipelines in Kotlin and Apache Kafka for a bank"

        patched = client.patch(f"/cvs/{cv['id']}", json={"content": new_content}, headers=auth_headers).json()

        assert skill_names(patched) == {"Kotlin", "Apache Kafka"}
        assert client.get(f"/cvs/{cv['id']}", headers=auth_headers).json() == patched

    def test_cv_without_known_skills_has_empty_list(self, client, auth_headers):
        cv = create_cv(client, auth_headers, content="Friendly person who likes hiking in the mountains every weekend.")
        assert cv["extracted_skills"] == []


class TestCVDerivedDataReset:
    @pytest.fixture
    def cv_with_skills(self, client, db, auth_headers) -> dict:
        cv = create_cv(client, auth_headers)
        row = db.get(CVDocument, uuid.UUID(cv["id"]))
        row.extracted_skills = STORED_SKILLS
        row.embedding = [0.1] * EMBEDDING_DIM
        db.commit()
        return cv

    def test_content_change_recomputes_skills_and_embedding(self, client, db, auth_headers, cv_with_skills):
        new_content = CV_CONTENT + " Terraform."
        response = client.patch(f"/cvs/{cv_with_skills['id']}", json={"content": new_content}, headers=auth_headers)
        assert response.status_code == 200
        assert "Terraform" in skill_names(response.json())
        assert "Rust" not in skill_names(response.json())

        db.expire_all()
        row = db.get(CVDocument, uuid.UUID(cv_with_skills["id"]))
        assert "Terraform" in {skill["skill"] for skill in row.extracted_skills}
        assert row.embedding == pytest.approx(embed_text(new_content))

    def test_embedding_is_stored_and_follows_content_only(self, client, db, auth_headers):
        cv = create_cv(client, auth_headers)
        cv_url = f"/cvs/{cv['id']}"
        assert "embedding" not in cv

        def stored_embedding() -> list[float]:
            db.expire_all()
            return db.get(CVDocument, uuid.UUID(cv["id"])).embedding

        created = stored_embedding()
        assert len(created) == EMBEDDING_DIM

        client.patch(cv_url, json={"name": "Renamed CV"}, headers=auth_headers)
        assert stored_embedding() == created

        client.patch(cv_url, json={"content": CV_CONTENT + " Also: Kubernetes, Terraform."}, headers=auth_headers)
        assert stored_embedding() != created

    def test_name_change_keeps_skills(self, client, auth_headers, cv_with_skills):
        response = client.patch(f"/cvs/{cv_with_skills['id']}", json={"name": "New"}, headers=auth_headers)
        assert response.json()["extracted_skills"] == STORED_SKILLS

    def test_same_content_keeps_skills(self, client, auth_headers, cv_with_skills):
        response = client.patch(f"/cvs/{cv_with_skills['id']}", json={"content": CV_CONTENT}, headers=auth_headers)
        assert response.json()["extracted_skills"] == STORED_SKILLS


class TestCVOfferSimilarityInDatabase:
    def test_postgres_scores_matching_offer_higher(self, client, db, auth_headers):
        cv = create_cv(
            client,
            auth_headers,
            content="Backend developer. Built REST APIs in Python and FastAPI with PostgreSQL databases.",
        )

        def similarity(description: str) -> float:
            response = client.post(
                "/jobs",
                json={"title": "Open position", "description": description},
                headers=auth_headers,
            )
            return db.scalar(
                select(1 - CVDocument.embedding.cosine_distance(JobOffer.embedding))
                .select_from(CVDocument)
                .join(JobOffer, JobOffer.id == uuid.UUID(response.json()["id"]))
                .where(CVDocument.id == uuid.UUID(cv["id"]))
            )

        matching = similarity("We are looking for a Python backend developer to build REST APIs with FastAPI.")
        unrelated = similarity("We are looking for a pastry chef to bake cakes and bread in our family bakery.")

        assert matching > unrelated


# ---------- Security ----------

class TestCVIsolation:
    def test_other_user_gets_404_everywhere(self, client, auth_headers, other_auth_headers):
        cv = create_cv(client, auth_headers)
        url = f"/cvs/{cv['id']}"

        assert client.get(url, headers=other_auth_headers).status_code == 404
        assert client.patch(url, json={"name": "Hacked"}, headers=other_auth_headers).status_code == 404
        assert client.delete(url, headers=other_auth_headers).status_code == 404
        assert client.get("/cvs", headers=other_auth_headers).json() == []

        # The owner's CV is untouched
        owner_view = client.get(url, headers=auth_headers)
        assert owner_view.status_code == 200
        assert owner_view.json()["name"] == CV_PAYLOAD["name"]

    def test_other_user_404_looks_like_missing_cv(self, client, auth_headers, other_auth_headers):
        cv = create_cv(client, auth_headers)
        foreign = client.get(f"/cvs/{cv['id']}", headers=other_auth_headers)
        missing = client.get(f"/cvs/{uuid.uuid4()}", headers=other_auth_headers)
        assert foreign.json() == missing.json()


class TestCVAuth:
    @pytest.mark.parametrize("method, path, kwargs", [
        ("post", "/cvs", {"json": CV_PAYLOAD}),
        ("post", "/cvs/upload", {"data": {"name": "CV"}, "files": {"file": ("cv.pdf", make_pdf(PDF_LINES), "application/pdf")}}),
        ("get", "/cvs", {}),
        ("get", f"/cvs/{uuid.uuid4()}", {}),
        ("patch", f"/cvs/{uuid.uuid4()}", {"json": {"name": "X"}}),
        ("delete", f"/cvs/{uuid.uuid4()}", {}),
    ])
    def test_requires_token(self, client, method, path, kwargs):
        assert client.request(method.upper(), path, **kwargs).status_code == 401


# ---------- Validation ----------

class TestCVValidation:
    @pytest.mark.parametrize("payload", [
        {**CV_PAYLOAD, "content": "x" * 49},
        {**CV_PAYLOAD, "name": ""},
        {**CV_PAYLOAD, "name": "x" * 101},
        {"name": "CV"},
        {"content": CV_CONTENT},
    ])
    def test_invalid_create_payload(self, client, auth_headers, payload):
        assert client.post("/cvs", json=payload, headers=auth_headers).status_code == 422

    @pytest.mark.parametrize("payload", [
        {"content": "too short"},
        {"name": ""},
        {"name": None},
        {"content": None},
    ])
    def test_invalid_patch_payload(self, client, auth_headers, payload):
        cv = create_cv(client, auth_headers)
        assert client.patch(f"/cvs/{cv['id']}", json=payload, headers=auth_headers).status_code == 422

    @pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
    def test_invalid_uuid_in_path(self, client, auth_headers, method):
        kwargs = {"json": {"name": "X"}} if method == "PATCH" else {}
        assert client.request(method, "/cvs/not-a-uuid", headers=auth_headers, **kwargs).status_code == 422


# ---------- PDF upload ----------

class TestCVUpload:
    def test_valid_pdf(self, client, registered_user, auth_headers):
        response = upload(client, auth_headers, make_pdf(PDF_LINES), name="From PDF")
        assert response.status_code == 201
        body = response.json()
        assert body["name"] == "From PDF"
        assert body["user_id"] == registered_user["id"]
        assert body["content"] == "\n".join(PDF_LINES)
        assert skill_names(body) >= {"Python", "FastAPI", "PostgreSQL", "Docker", "Git"}

        listed = client.get("/cvs", headers=auth_headers).json()
        assert [item["id"] for item in listed] == [body["id"]]

    def test_pdf_cv_gets_an_embedding(self, client, db, auth_headers):
        body = upload(client, auth_headers, make_pdf(PDF_LINES)).json()
        assert len(db.get(CVDocument, uuid.UUID(body["id"])).embedding) == EMBEDDING_DIM

    def test_not_a_pdf(self, client, auth_headers):
        response = upload(client, auth_headers, b"Just plain text, " * 10, filename="cv.txt", content_type="text/plain")
        assert response.status_code == 422
        assert "not a valid PDF" in response.json()["detail"]

    def test_text_file_disguised_as_pdf(self, client, auth_headers):
        response = upload(client, auth_headers, b"Just plain text, " * 10)
        assert response.status_code == 422

    def test_corrupted_pdf(self, client, auth_headers):
        response = upload(client, auth_headers, b"%PDF-1.4\n" + b"\x00garbage" * 100)
        assert response.status_code == 422
        assert "not a valid PDF" in response.json()["detail"]

    def test_pdf_without_text_layer(self, client, auth_headers):
        response = upload(client, auth_headers, make_pdf([]))
        assert response.status_code == 422
        assert "paste" in response.json()["detail"]

    def test_pdf_with_too_little_text(self, client, auth_headers):
        assert upload(client, auth_headers, make_pdf(["Page 1"])).status_code == 422

    def test_too_large_file(self, client, auth_headers):
        data = make_pdf(PDF_LINES) + b"\n%" + b"x" * MAX_PDF_SIZE_BYTES
        response = upload(client, auth_headers, data)
        assert response.status_code == 413

    def test_failed_upload_creates_nothing(self, client, auth_headers):
        upload(client, auth_headers, make_pdf([]))
        assert client.get("/cvs", headers=auth_headers).json() == []

    @pytest.mark.parametrize("name", ["", "x" * 101])
    def test_invalid_name(self, client, auth_headers, name):
        assert upload(client, auth_headers, make_pdf(PDF_LINES), name=name).status_code == 422

    def test_missing_file(self, client, auth_headers):
        assert client.post("/cvs/upload", data={"name": "CV"}, headers=auth_headers).status_code == 422


class TestCVUploadWordSpacing:
    LINES = [
        "EXPERIENCE",
        "Built REST API with Docker and Kubernetes",
        "Wrote automated tests for every new feature",
    ]

    def test_small_font_words_without_space_characters(self, client, auth_headers):
        pdf = make_pdf(self.LINES, font_size=10, separate_words=True)
        body = upload(client, auth_headers, pdf).json()
        assert body["content"] == "\n".join(self.LINES)
        assert skill_names(body) >= {"Docker", "Kubernetes"}

    def test_spaced_out_heading_stays_one_word(self, client, auth_headers):
        body = upload(client, auth_headers, make_pdf(self.LINES, letter_spacing=0.1)).json()
        assert body["content"] == "\n".join(self.LINES)
        assert "E X P E R I E N C E" not in body["content"]
        docker = next(skill for skill in body["extracted_skills"] if skill["skill"] == "Docker")
        assert docker["evidence"][0]["section"] == "experience"


class TestCVUploadTwoColumns:
    # A sidebar on the left and the main column on the right, with lines at the same heights
    LEFT = ["Contact", "Phone: 123 456 789"]
    RIGHT = ["Experience", "Built services in Docker"]

    def test_columns_are_read_one_after_another(self, client, auth_headers):
        lines = [(40, 720 - 14 * row, text) for row, text in enumerate(self.LEFT)]
        lines += [(300, 720 - 14 * row, text) for row, text in enumerate(self.RIGHT)]
        body = upload(client, auth_headers, make_positioned_pdf(lines)).json()
        assert body["content"] == "\n".join(self.LEFT) + "\n\n" + "\n".join(self.RIGHT)
        docker = next(skill for skill in body["extracted_skills"] if skill["skill"] == "Docker")
        assert docker["evidence"][0]["section"] == "experience"


class TestTextNormalization:
    def test_strips_trailing_spaces_and_extra_blank_lines(self):
        raw = "  Jan Kowalski   \n\n\n\nPython   \t\n\n\nSQL\n\n"
        assert _normalize(raw) == "Jan Kowalski\n\nPython\n\nSQL"
