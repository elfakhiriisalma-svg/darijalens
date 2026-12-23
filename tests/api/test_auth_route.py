"""Tests de l'inscription, de la connexion et de la protection des routes."""

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import ROLE_ADMIN, User, create_first_admin
from app.security import create_token, hash_password, read_token, verify_password


@pytest.fixture
def client(db_client: TestClient) -> TestClient:
    return db_client


PASSWORD = "motdepasse-solide"


def credentials(email: str = "salma@example.com", password: str = PASSWORD) -> dict:
    return {"email": email, "password": password, "first_name": "Salma", "last_name": "Elfakhiri"}


def test_register_returns_a_token_and_the_user(client: TestClient) -> None:
    response = client.post("/auth/register", json=credentials("Salma@Example.com "))
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "salma@example.com"  # minuscules, sans espaces
    assert body["user"]["role"] == "user"
    assert body["user"]["first_name"] == "Salma"
    assert body["user"]["last_name"] == "Elfakhiri"
    assert body["user"]["warned"] is False
    assert "password" not in str(body)


def test_the_password_is_never_stored_in_clear(client: TestClient, engine) -> None:
    client.post("/auth/register", json=credentials())
    with Session(engine) as session:
        stored = session.scalar(select(User)).password_hash
    assert PASSWORD not in stored
    assert verify_password(PASSWORD, stored)


def test_register_refuses_an_existing_email(client: TestClient) -> None:
    client.post("/auth/register", json=credentials())
    response = client.post("/auth/register", json=credentials("SALMA@example.com"))
    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "pas-un-email", "password": PASSWORD},
        {"email": "a@b.co", "password": "court"},
        {"email": "a@b.co", "password": "x" * 129},
        {"email": "a@b.co", "password": PASSWORD},  # sans prénom ni nom
        {"email": "a@b.co", "password": PASSWORD, "first_name": "  ", "last_name": "Nom"},
    ],
)
def test_register_rejects_invalid_input(client: TestClient, payload: dict) -> None:
    assert client.post("/auth/register", json=payload).status_code == 422


def test_login_with_the_right_password(client: TestClient) -> None:
    client.post("/auth/register", json=credentials())
    response = client.post("/auth/login", json=credentials())
    assert response.status_code == 200
    assert response.json()["user"]["email"] == "salma@example.com"


@pytest.mark.parametrize(
    "payload",
    [credentials(password="mauvais-mot-de-passe"), credentials("inconnu@example.com")],
)
def test_login_failure_says_the_same_thing_for_both_causes(
    client: TestClient, payload: dict
) -> None:
    client.post("/auth/register", json=credentials())
    response = client.post("/auth/login", json=payload)
    assert response.status_code == 401
    assert response.json()["detail"] == "E-mail ou mot de passe incorrect."


def test_me_returns_the_connected_account(client: TestClient, sign_up) -> None:
    headers = sign_up(client)
    assert client.get("/auth/me", headers=headers).json()["email"] == "salma@example.com"


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/analyze"),
        ("post", "/offensive"),
        ("post", "/sentiment"),
        ("post", "/translate"),
        ("post", "/history"),
        ("get", "/stats"),
        ("get", "/auth/me"),
    ],
)
def test_protected_routes_need_a_login(client: TestClient, method: str, path: str) -> None:
    response = client.request(method.upper(), path, json={"text": "salam"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_a_forged_or_expired_token_is_refused(client: TestClient) -> None:
    forged = jwt.encode(
        {"sub": "1"}, "une-autre-cle-secrete-assez-longue-pour-hs256", algorithm="HS256"
    )
    for token in (forged, "n-importe-quoi"):
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401


def test_a_blocked_user_is_cut_off_immediately(client: TestClient, engine, sign_up) -> None:
    headers = sign_up(client)
    with Session(engine) as session:
        session.scalar(select(User)).is_blocked = True
        session.commit()
    assert client.get("/auth/me", headers=headers).status_code == 403
    login = client.post("/auth/login", json=credentials())
    assert login.status_code == 403
    assert "bloqué" in login.json()["detail"]


def test_tokens_round_trip_and_reject_garbage() -> None:
    assert read_token(create_token(42)) == 42
    assert read_token("pas-un-jeton") is None


def test_password_hashes_are_salted() -> None:
    assert hash_password("abcdefgh") != hash_password("abcdefgh")
    assert not verify_password("abcdefgh", "format-invalide")


def test_first_admin_is_created_once(engine, monkeypatch) -> None:
    settings = get_settings().model_copy(
        update={"admin_email": "Admin@Example.com", "admin_password": "admin-motdepasse"}
    )
    monkeypatch.setattr("app.db.get_settings", lambda: settings)
    monkeypatch.setattr("app.db.get_engine", lambda: engine)
    create_first_admin()
    create_first_admin()  # le deuxième appel ne crée rien
    with Session(engine) as session:
        admins = session.scalars(select(User)).all()
    assert [(a.email, a.role) for a in admins] == [("admin@example.com", ROLE_ADMIN)]
    assert verify_password("admin-motdepasse", admins[0].password_hash)


def test_no_admin_is_created_without_settings(engine, monkeypatch) -> None:
    # Sans ADMIN_EMAIL ni ADMIN_PASSWORD, même si le fichier .env du poste les définit.
    settings = get_settings().model_copy(update={"admin_email": "", "admin_password": ""})
    monkeypatch.setattr("app.db.get_settings", lambda: settings)
    monkeypatch.setattr("app.db.get_engine", lambda: engine)
    create_first_admin()
    with Session(engine) as session:
        assert session.scalar(select(User)) is None
