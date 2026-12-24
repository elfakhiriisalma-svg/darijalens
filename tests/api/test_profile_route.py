"""Tests de la page profil : nom, photo, mot de passe, suppression du compte."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import ROLE_ADMIN, Analysis, User

PIXEL = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
)


@pytest.fixture
def client(db_client: TestClient) -> TestClient:
    return db_client


def test_update_the_name(client: TestClient, sign_up) -> None:
    headers = sign_up(client)
    response = client.patch(
        "/auth/me", json={"first_name": "  Douae ", "last_name": "Zikki"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["first_name"] == "Douae"
    assert client.get("/auth/me", headers=headers).json()["last_name"] == "Zikki"


def test_only_the_sent_fields_change(client: TestClient, sign_up) -> None:
    headers = sign_up(client)
    client.patch("/auth/me", json={"first_name": "Nouveau"}, headers=headers)
    body = client.get("/auth/me", headers=headers).json()
    assert body["first_name"] == "Nouveau"
    assert body["last_name"] == "Test"


def test_set_then_remove_the_photo(client: TestClient, sign_up) -> None:
    headers = sign_up(client)
    assert (
        client.patch("/auth/me", json={"avatar": PIXEL}, headers=headers).json()["avatar"] == PIXEL
    )
    assert client.get("/auth/me", headers=headers).json()["avatar"] == PIXEL
    assert client.patch("/auth/me", json={"avatar": None}, headers=headers).json()["avatar"] is None


@pytest.mark.parametrize(
    "avatar",
    ["https://example.com/a.png", "data:text/html;base64,AAAA", "data:image/svg+xml;base64,AAAA"],
)
def test_the_photo_must_be_a_png_jpeg_or_webp_data_url(
    client: TestClient, sign_up, avatar: str
) -> None:
    headers = sign_up(client)
    assert client.patch("/auth/me", json={"avatar": avatar}, headers=headers).status_code == 422


def test_an_empty_name_is_refused(client: TestClient, sign_up) -> None:
    headers = sign_up(client)
    assert client.patch("/auth/me", json={"first_name": "   "}, headers=headers).status_code == 422


def test_profile_routes_need_a_login(client: TestClient) -> None:
    assert client.patch("/auth/me", json={"first_name": "A"}).status_code == 401
    assert (
        client.post(
            "/auth/password", json={"current_password": "x", "new_password": "12345678"}
        ).status_code
        == 401
    )


def test_change_password(client: TestClient, sign_up, password: str) -> None:
    headers = sign_up(client)
    response = client.post(
        "/auth/password",
        json={"current_password": password, "new_password": "nouveau-mot-de-passe"},
        headers=headers,
    )
    assert response.status_code == 204
    old = client.post("/auth/login", json={"email": "salma@example.com", "password": password})
    new = client.post(
        "/auth/login", json={"email": "salma@example.com", "password": "nouveau-mot-de-passe"}
    )
    assert old.status_code == 401
    assert new.status_code == 200


def test_change_password_needs_the_current_one(client: TestClient, sign_up) -> None:
    headers = sign_up(client)
    response = client.post(
        "/auth/password",
        json={"current_password": "faux-mot-de-passe", "new_password": "nouveau-mot-de-passe"},
        headers=headers,
    )
    assert response.status_code == 400


def test_delete_account_removes_the_user_and_the_history(
    client: TestClient, sign_up, engine, password: str
) -> None:
    headers = sign_up(client)
    client.post(
        "/history",
        json={
            "text": "salam",
            "script": "latin",
            "sentiment": "positive",
            "sentiment_score": 0.9,
            "offensive": "non_offensive",
            "offensive_score": 0.1,
        },
        headers=headers,
    )
    response = client.post("/auth/delete-account", json={"password": password}, headers=headers)
    assert response.status_code == 204
    with Session(engine) as session:
        assert session.scalar(select(User).where(User.email == "salma@example.com")) is None
        assert session.scalars(select(Analysis)).all() == []
    assert (
        client.post(
            "/auth/login", json={"email": "salma@example.com", "password": password}
        ).status_code
        == 401
    )


def test_delete_account_needs_the_right_password(client: TestClient, sign_up) -> None:
    headers = sign_up(client)
    assert (
        client.post("/auth/delete-account", json={"password": "faux"}, headers=headers).status_code
        == 400
    )
    assert client.get("/auth/me", headers=headers).status_code == 200


def test_an_admin_cannot_delete_the_account(
    client: TestClient, sign_up, engine, password: str
) -> None:
    headers = sign_up(client)
    with Session(engine) as session:
        user = session.scalar(select(User))
        user.role = ROLE_ADMIN
        session.commit()
    assert (
        client.post(
            "/auth/delete-account", json={"password": password}, headers=headers
        ).status_code
        == 409
    )


def test_an_old_database_gets_the_photo_column() -> None:
    from sqlalchemy import create_engine, inspect, text
    from sqlalchemy.pool import StaticPool

    from app.db import _add_missing_columns

    engine = create_engine("sqlite://", poolclass=StaticPool)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT)"))
    _add_missing_columns(engine)
    assert "avatar" in {column["name"] for column in inspect(engine).get_columns("users")}
    _add_missing_columns(engine)  # une 2e fois : rien ne casse
