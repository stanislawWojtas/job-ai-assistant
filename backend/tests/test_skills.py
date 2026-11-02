import json
import re
import uuid
from concurrent.futures import ThreadPoolExecutor, wait

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select

from app.core.constants import SKILLS_SEED_PATH
from app.models.skill import Skill
from app.repositories.user_skill_repository import UserSkillRepository
from app.services.skill_seed import InvalidSkillDictionary, load_skill_entries, seed_skills

UNKNOWN_SKILL_ID = 2_000_000_000
CONCURRENT_PUT_WAIT_SECONDS = 1


def entry(name: str, category: str = "tool", aliases: list[str] | None = None, implies: list[str] | None = None) -> dict:
    return {"name": name, "category": category, "aliases": aliases or [], "implies": implies or []}


def skill_ids(client, headers, *names: str) -> list[int]:
    ids_by_name = {skill["name"]: skill["id"] for skill in client.get("/skills", headers=headers).json()}
    return [ids_by_name[name] for name in names]


def profile_names(client, headers) -> list[str]:
    response = client.get("/me/skills", headers=headers)
    assert response.status_code == 200
    return [skill["name"] for skill in response.json()]


class TestSkillDictionary:
    def test_lists_whole_dictionary_sorted_by_name(self, client, auth_headers):
        response = client.get("/skills", headers=auth_headers)
        assert response.status_code == 200
        names = [skill["name"] for skill in response.json()]
        assert {skill.name for skill in load_skill_entries(SKILLS_SEED_PATH)} <= set(names)
        # The database collation (en_US.utf8) ignores case and punctuation, so ".NET" sorts under "N"
        assert names == sorted(names, key=lambda name: re.sub(r"[^a-z0-9]", "", name.lower()))

    def test_returns_aliases_and_implies(self, client, auth_headers):
        skills = {skill["name"]: skill for skill in client.get("/skills", headers=auth_headers).json()}
        assert skills["TypeScript"]["aliases"] == ["TS"]
        assert skills["TypeScript"]["implies"] == ["JavaScript"]
        assert skills["TypeScript"]["category"] == "language"


class TestSkillSeed:
    def test_second_run_does_not_change_skill_count(self, db):
        before = db.scalar(select(func.count()).select_from(Skill))
        seed_skills(db)
        assert db.scalar(select(func.count()).select_from(Skill)) == before

    def test_updates_existing_skill(self, db):
        skill = db.scalar(select(Skill).where(Skill.name == "TypeScript"))
        skill.category = "tool"
        skill.aliases = []
        skill.implies = []
        db.commit()

        seed_skills(db)

        db.refresh(skill)
        assert skill.category == "language"
        assert skill.aliases == ["TS"]
        assert skill.implies == ["JavaScript"]

    def test_does_not_delete_skill_missing_from_file(self, db):
        extra = Skill(name="pytest_extra_skill")
        db.add(extra)
        db.commit()
        try:
            seed_skills(db)
            assert db.scalar(select(Skill).where(Skill.name == "pytest_extra_skill")) is not None
        finally:
            db.delete(extra)
            db.commit()

    def test_real_dictionary_is_valid(self):
        assert load_skill_entries(SKILLS_SEED_PATH)

    @pytest.mark.parametrize("entries", [
        [entry("A", aliases=["X"]), entry("B", aliases=["x"])],
        [entry("A", aliases=["b"]), entry("B")],
        [entry("A", aliases=["a"])],
        [entry("A"), entry("a")],
        [entry("A", implies=["Missing"])],
    ])
    def test_inconsistent_file_is_rejected(self, tmp_path, entries):
        path = tmp_path / "skills.json"
        path.write_text(json.dumps(entries), encoding="utf-8")
        with pytest.raises(InvalidSkillDictionary):
            load_skill_entries(path)

    @pytest.mark.parametrize("entries", [
        [entry("A", category="soft")],
        [{"name": "A", "category": "tool", "aliases": []}],
        [{**entry("A"), "weight": 1}],
    ])
    def test_malformed_entry_is_rejected(self, tmp_path, entries):
        path = tmp_path / "skills.json"
        path.write_text(json.dumps(entries), encoding="utf-8")
        with pytest.raises(ValidationError):
            load_skill_entries(path)


class TestUserSkillProfile:
    def test_new_user_has_empty_profile(self, client, auth_headers):
        assert profile_names(client, auth_headers) == []

    def test_put_sets_and_replaces_profile(self, client, auth_headers):
        ids = skill_ids(client, auth_headers, "Python", "Docker", "Git")

        response = client.put("/me/skills", json={"skill_ids": ids}, headers=auth_headers)
        assert response.status_code == 200
        assert [skill["name"] for skill in response.json()] == ["Docker", "Git", "Python"]
        assert profile_names(client, auth_headers) == ["Docker", "Git", "Python"]

        response = client.put("/me/skills", json={"skill_ids": ids[:1]}, headers=auth_headers)
        assert [skill["name"] for skill in response.json()] == ["Python"]
        assert profile_names(client, auth_headers) == ["Python"]

    def test_put_empty_list_clears_profile(self, client, auth_headers):
        ids = skill_ids(client, auth_headers, "Python")
        client.put("/me/skills", json={"skill_ids": ids}, headers=auth_headers)

        response = client.put("/me/skills", json={"skill_ids": []}, headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == []
        assert profile_names(client, auth_headers) == []

    def test_duplicates_in_request_are_ignored(self, client, auth_headers):
        python_id = skill_ids(client, auth_headers, "Python")[0]
        response = client.put("/me/skills", json={"skill_ids": [python_id, python_id]}, headers=auth_headers)
        assert response.status_code == 200
        assert [skill["name"] for skill in response.json()] == ["Python"]


class TestUserSkillConcurrency:
    def test_put_waits_for_open_replacement_and_overwrites_it(self, client, db, registered_user, auth_headers):
        python_id, docker_id = skill_ids(client, auth_headers, "Python", "Docker")

        # An uncommitted replacement stands in for a first PUT that is still in progress
        UserSkillRepository(db).replace_for_user(uuid.UUID(registered_user["id"]), [python_id])

        with ThreadPoolExecutor(max_workers=1) as executor:
            second_put = executor.submit(client.put, "/me/skills", json={"skill_ids": [docker_id]}, headers=auth_headers)
            wait([second_put], timeout=CONCURRENT_PUT_WAIT_SECONDS)
            assert not second_put.done()

            db.commit()
            assert second_put.result().status_code == 200

        assert profile_names(client, auth_headers) == ["Docker"]


class TestUserSkillIsolation:
    def test_profile_is_not_visible_to_other_user(self, client, auth_headers, other_auth_headers):
        ids = skill_ids(client, auth_headers, "Python")
        client.put("/me/skills", json={"skill_ids": ids}, headers=auth_headers)

        assert profile_names(client, other_auth_headers) == []

    def test_put_of_other_user_does_not_change_profile(self, client, auth_headers, other_auth_headers):
        python_id, docker_id = skill_ids(client, auth_headers, "Python", "Docker")
        client.put("/me/skills", json={"skill_ids": [python_id]}, headers=auth_headers)

        response = client.put("/me/skills", json={"skill_ids": [docker_id]}, headers=other_auth_headers)
        assert response.status_code == 200
        assert profile_names(client, auth_headers) == ["Python"]
        assert profile_names(client, other_auth_headers) == ["Docker"]

        client.put("/me/skills", json={"skill_ids": []}, headers=other_auth_headers)
        assert profile_names(client, auth_headers) == ["Python"]


class TestSkillsAuth:
    @pytest.mark.parametrize("method, path, kwargs", [
        ("get", "/skills", {}),
        ("get", "/me/skills", {}),
        ("put", "/me/skills", {"json": {"skill_ids": []}}),
    ])
    def test_requires_token(self, client, method, path, kwargs):
        assert client.request(method.upper(), path, **kwargs).status_code == 401


class TestSkillsValidation:
    def test_unknown_skill_id_returns_422_and_keeps_profile(self, client, auth_headers):
        python_id, docker_id = skill_ids(client, auth_headers, "Python", "Docker")
        client.put("/me/skills", json={"skill_ids": [python_id]}, headers=auth_headers)

        response = client.put("/me/skills", json={"skill_ids": [docker_id, UNKNOWN_SKILL_ID]}, headers=auth_headers)
        assert response.status_code == 422
        assert str(UNKNOWN_SKILL_ID) in response.json()["detail"]
        assert profile_names(client, auth_headers) == ["Python"]

    @pytest.mark.parametrize("skill_id", [2**31, 10**30, 0, -1, -(2**31) - 1, -(10**30)])
    def test_out_of_range_skill_id_returns_422(self, client, auth_headers, skill_id):
        assert client.put("/me/skills", json={"skill_ids": [skill_id]}, headers=auth_headers).status_code == 422

    @pytest.mark.parametrize("payload", [
        {},
        {"skill_ids": None},
        {"skill_ids": 1},
        {"skill_ids": "Python"},
        {"skill_ids": ["Python"]},
    ])
    def test_invalid_payload(self, client, auth_headers, payload):
        assert client.put("/me/skills", json=payload, headers=auth_headers).status_code == 422
