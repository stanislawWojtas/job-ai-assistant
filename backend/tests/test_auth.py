import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.config import settings
from app.core.constants import LOGIN_RATE_LIMIT, REFRESH_TOKEN_COOKIE_NAME
from app.main import app
from app.models.refresh_token import RefreshToken
from app.models.user import User
from tests.conftest import TEST_PASSWORD


def make_token(payload: dict, key: str = settings.JWT_SECRET_KEY, algorithm: str = "HS256") -> str:
    return jwt.encode(payload, key, algorithm=algorithm)


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def login(client: TestClient, user: dict, password: str | None = None):
    return client.post("/auth/login", data={"username": user["email"], "password": password or user["password"]})


def refresh_tokens_of(db, user: dict) -> list[RefreshToken]:
    db.expire_all()
    return list(db.scalars(select(RefreshToken).where(RefreshToken.user_id == uuid.UUID(user["id"]))))


# ---------- Registration ----------

class TestRegister:
    def test_success_returns_public_fields_only(self, client, make_email):
        email = make_email()
        response = client.post("/auth/register", json={"email": email, "password": TEST_PASSWORD})

        assert response.status_code == 201
        body = response.json()
        assert set(body) == {"id", "email", "created_at"}
        assert body["email"] == email
        uuid.UUID(body["id"])

    def test_password_is_hashed_in_db(self, client, db, registered_user):
        user = db.get(User, uuid.UUID(registered_user["id"]))
        assert user.password_hash != TEST_PASSWORD
        assert user.password_hash.startswith("$argon2")

    def test_same_password_gives_different_hashes(self, client, db, make_email):
        ids = [
            client.post("/auth/register", json={"email": make_email(), "password": TEST_PASSWORD}).json()["id"]
            for _ in range(2)
        ]
        hashes = {db.get(User, uuid.UUID(i)).password_hash for i in ids}
        assert len(hashes) == 2

    def test_duplicate_email_conflict(self, client, registered_user):
        response = client.post(
            "/auth/register", json={"email": registered_user["email"], "password": "otherpass123"}
        )
        assert response.status_code == 409

    def test_duplicate_email_different_case_conflict(self, client, registered_user):
        response = client.post(
            "/auth/register", json={"email": registered_user["email"].upper(), "password": TEST_PASSWORD}
        )
        assert response.status_code == 409

    def test_email_is_stored_lowercase(self, client, make_email):
        email = make_email().replace("pytest_", "pytest_MiXeD")
        response = client.post("/auth/register", json={"email": email, "password": TEST_PASSWORD})
        assert response.status_code == 201
        assert response.json()["email"] == email.lower()

    @pytest.mark.parametrize("length, expected", [(7, 422), (8, 201), (128, 201), (129, 422)])
    def test_password_length_boundaries(self, client, make_email, length, expected):
        response = client.post("/auth/register", json={"email": make_email(), "password": "a" * length})
        assert response.status_code == expected

    def test_unicode_password(self, client, make_email):
        email = make_email()
        password = "zażółćgęśląjaźń🔒"
        assert client.post("/auth/register", json={"email": email, "password": password}).status_code == 201
        response = client.post("/auth/login", data={"username": email, "password": password})
        assert response.status_code == 200

    @pytest.mark.parametrize("email", ["not-an-email", "missing@", "@example.com", "a b@example.com", ""])
    def test_invalid_email(self, client, email):
        response = client.post("/auth/register", json={"email": email, "password": TEST_PASSWORD})
        assert response.status_code == 422

    def test_email_too_long(self, client):
        email = "pytest_" + "a" * 40 + "@example.com"
        assert len(email) > 50
        response = client.post("/auth/register", json={"email": email, "password": TEST_PASSWORD})
        assert response.status_code == 422

    @pytest.mark.parametrize("body", [{}, {"email": "pytest_x@example.com"}, {"password": TEST_PASSWORD}])
    def test_missing_fields(self, client, body):
        assert client.post("/auth/register", json=body).status_code == 422

    def test_concurrent_registration_same_email(self, db, make_email):
        """
        Only one request may succeed, the rest must get 409 (not 500 from IntegrityError)
        """
        email = make_email()

        def register(_):
            with TestClient(app) as c:
                return c.post("/auth/register", json={"email": email, "password": TEST_PASSWORD}).status_code

        with ThreadPoolExecutor(max_workers=5) as pool:
            codes = list(pool.map(register, range(5)))

        assert sorted(codes) == [201, 409, 409, 409, 409]
        assert db.scalar(select(func.count()).select_from(User).where(User.email == email)) == 1


# ---------- Login ----------

class TestLogin:
    def test_success(self, client, registered_user):
        response = client.post(
            "/auth/login",
            data={"username": registered_user["email"], "password": registered_user["password"]},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["token_type"] == "bearer"
        payload = jwt.decode(body["access_token"], settings.JWT_SECRET_KEY, algorithms=["HS256"])
        assert payload["sub"] == registered_user["id"]
        assert payload["exp"] - payload["iat"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    def test_email_case_insensitive(self, client, registered_user):
        response = client.post(
            "/auth/login",
            data={"username": registered_user["email"].upper(), "password": registered_user["password"]},
        )
        assert response.status_code == 200

    def test_wrong_password_and_unknown_email_look_the_same(self, client, registered_user, make_email):
        wrong_password = client.post(
            "/auth/login", data={"username": registered_user["email"], "password": "wrongpass123"}
        )
        unknown_email = client.post(
            "/auth/login", data={"username": make_email(), "password": TEST_PASSWORD}
        )
        assert wrong_password.status_code == unknown_email.status_code == 401
        assert wrong_password.json() == unknown_email.json()
        assert wrong_password.headers["www-authenticate"] == "Bearer"

    def test_password_is_case_sensitive(self, client, registered_user):
        response = client.post(
            "/auth/login",
            data={"username": registered_user["email"], "password": registered_user["password"].upper()},
        )
        assert response.status_code == 401

    def test_json_body_instead_of_form(self, client, registered_user):
        response = client.post(
            "/auth/login",
            json={"username": registered_user["email"], "password": registered_user["password"]},
        )
        assert response.status_code == 422

    @pytest.mark.parametrize("data", [{}, {"username": "pytest_x@example.com"}, {"password": TEST_PASSWORD}])
    def test_missing_fields(self, client, data):
        assert client.post("/auth/login", data=data).status_code == 422


class TestLoginRateLimit:
    def test_too_many_attempts_return_429(self, client, registered_user):
        for _ in range(LOGIN_RATE_LIMIT):
            assert login(client, registered_user, password="wrongpass123").status_code == 401

        # Blocked even with the right password, otherwise guessing could go on
        assert login(client, registered_user).status_code == 429

    def test_limit_is_per_email(self, client, registered_user, make_email):
        for _ in range(LOGIN_RATE_LIMIT):
            login(client, registered_user, password="wrongpass123")

        other = {"email": make_email(), "password": TEST_PASSWORD}
        client.post("/auth/register", json=other)
        assert login(client, other).status_code == 200

    def test_email_case_does_not_bypass_the_limit(self, client, registered_user):
        for _ in range(LOGIN_RATE_LIMIT):
            login(client, registered_user, password="wrongpass123")

        upper = {**registered_user, "email": registered_user["email"].upper()}
        assert login(client, upper).status_code == 429


# ---------- Refresh tokens ----------

class TestRefresh:
    def test_login_sets_http_only_cookie(self, client, db, registered_user):
        response = login(client, registered_user)

        cookie = response.headers["set-cookie"]
        assert cookie.startswith(f"{REFRESH_TOKEN_COOKIE_NAME}=")
        assert "HttpOnly" in cookie
        assert "SameSite=strict" in cookie
        assert "Path=/" in cookie
        assert REFRESH_TOKEN_COOKIE_NAME not in response.json()
        # Only the hash is stored
        stored = refresh_tokens_of(db, registered_user)
        assert len(stored) == 1
        assert stored[0].token_hash != client.cookies[REFRESH_TOKEN_COOKIE_NAME]

    def test_refresh_returns_new_access_token(self, client, registered_user):
        login(client, registered_user)

        response = client.post("/auth/refresh")
        assert response.status_code == 200
        access_token = response.json()["access_token"]
        assert client.get("/auth/me", headers=bearer(access_token)).json()["id"] == registered_user["id"]

    def test_refresh_rotates_the_token(self, client, db, registered_user):
        login(client, registered_user)
        old_token = client.cookies[REFRESH_TOKEN_COOKIE_NAME]

        assert client.post("/auth/refresh").status_code == 200
        new_token = client.cookies[REFRESH_TOKEN_COOKIE_NAME]
        assert new_token != old_token
        assert len(refresh_tokens_of(db, registered_user)) == 1

        # The old token is single use
        client.cookies.set(REFRESH_TOKEN_COOKIE_NAME, old_token)
        assert client.post("/auth/refresh").status_code == 401

    def test_without_cookie(self, client):
        assert client.post("/auth/refresh").status_code == 401

    def test_unknown_token(self, client):
        client.cookies.set(REFRESH_TOKEN_COOKIE_NAME, "not-a-real-token")
        assert client.post("/auth/refresh").status_code == 401

    def test_access_token_is_not_a_refresh_token(self, client, registered_user):
        access_token = login(client, registered_user).json()["access_token"]
        client.cookies.set(REFRESH_TOKEN_COOKIE_NAME, access_token)
        assert client.post("/auth/refresh").status_code == 401

    def test_expired_token(self, client, db, registered_user):
        login(client, registered_user)
        stored = refresh_tokens_of(db, registered_user)[0]
        stored.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()

        assert client.post("/auth/refresh").status_code == 401

    def test_each_login_gets_its_own_token(self, client, db, registered_user):
        # Two devices: logging in on the second must not log out the first
        login(client, registered_user)
        login(client, registered_user)
        assert len(refresh_tokens_of(db, registered_user)) == 2

    def test_tokens_of_deleted_user_are_deleted(self, client, db, registered_user):
        login(client, registered_user)
        db.delete(db.get(User, uuid.UUID(registered_user["id"])))
        db.commit()

        assert client.post("/auth/refresh").status_code == 401


class TestLogout:
    def test_logout_revokes_token_and_clears_cookie(self, client, db, registered_user):
        login(client, registered_user)
        token = client.cookies[REFRESH_TOKEN_COOKIE_NAME]

        response = client.post("/auth/logout")
        assert response.status_code == 204
        assert REFRESH_TOKEN_COOKIE_NAME not in client.cookies
        assert refresh_tokens_of(db, registered_user) == []

        client.cookies.set(REFRESH_TOKEN_COOKIE_NAME, token)
        assert client.post("/auth/refresh").status_code == 401

    def test_logout_keeps_other_sessions(self, client, db, registered_user):
        with TestClient(app) as other_device:
            login(other_device, registered_user)
            login(client, registered_user)

            assert client.post("/auth/logout").status_code == 204
            assert other_device.post("/auth/refresh").status_code == 200

    def test_logout_without_cookie(self, client):
        assert client.post("/auth/logout").status_code == 204


# ---------- Protected endpoints / tokens ----------

class TestMe:
    def test_returns_current_user(self, client, registered_user, auth_headers):
        response = client.get("/auth/me", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == registered_user["id"]

    def test_no_token(self, client):
        response = client.get("/auth/me")
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"

    @pytest.mark.parametrize("header", ["Bearer", "Bearer ", "Bearer abc.def.ghi", "Basic dXNlcjpwYXNz", "garbage"])
    def test_malformed_authorization_header(self, client, header):
        assert client.get("/auth/me", headers={"Authorization": header}).status_code == 401

    def test_expired_token(self, client, registered_user):
        past = datetime.now(timezone.utc) - timedelta(minutes=5)
        token = make_token({"sub": registered_user["id"], "iat": past - timedelta(hours=1), "exp": past})
        assert client.get("/auth/me", headers=bearer(token)).status_code == 401

    def test_token_signed_with_other_secret(self, client, registered_user):
        token = make_token({"sub": registered_user["id"]}, key="attacker-secret-attacker-secret-32b")
        assert client.get("/auth/me", headers=bearer(token)).status_code == 401

    def test_alg_none_token_rejected(self, client, registered_user):
        token = jwt.encode({"sub": registered_user["id"]}, key=None, algorithm="none")
        assert client.get("/auth/me", headers=bearer(token)).status_code == 401

    def test_tampered_payload_rejected(self, client, auth_headers, make_email):
        other_id = client.post(
            "/auth/register", json={"email": make_email(), "password": TEST_PASSWORD}
        ).json()["id"]
        header, _, signature = auth_headers["Authorization"].removeprefix("Bearer ").split(".")
        forged_payload = make_token({"sub": other_id}).split(".")[1]
        forged = f"{header}.{forged_payload}.{signature}"
        assert client.get("/auth/me", headers=bearer(forged)).status_code == 401

    @pytest.mark.parametrize("payload", [{}, {"sub": "not-a-uuid"}, {"sub": 123}])
    def test_invalid_sub_claim(self, client, payload):
        assert client.get("/auth/me", headers=bearer(make_token(payload))).status_code == 401

    def test_token_without_exp_is_rejected(self, client, registered_user):
        token = make_token({"sub": registered_user["id"]})
        assert client.get("/auth/me", headers=bearer(token)).status_code == 401

    def test_valid_token_for_nonexistent_user(self, client):
        token = make_token({"sub": str(uuid.uuid4()), "exp": datetime.now(timezone.utc) + timedelta(minutes=5)})
        assert client.get("/auth/me", headers=bearer(token)).status_code == 401

    def test_token_of_deleted_user(self, client, db, registered_user, auth_headers):
        db.delete(db.get(User, uuid.UUID(registered_user["id"])))
        db.commit()
        assert client.get("/auth/me", headers=auth_headers).status_code == 401

