"""Tests de l'espace administrateur : surveillance, blocage d'un texte ou d'un utilisateur."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import ROLE_ADMIN, Analysis, User


@pytest.fixture
def client(db_client: TestClient) -> TestClient:
    return db_client


@pytest.fixture(autouse=True)
def small_thresholds(monkeypatch) -> None:
    """Seuil d'alerte : 30 % d'offensants, à partir de 4 textes (plus facile à tester)."""
    settings = Settings(flag_min_texts=4, flag_offensive_share=0.3)
    monkeypatch.setattr("app.moderation.get_settings", lambda: settings)


@pytest.fixture
def admin(client: TestClient, engine, sign_up) -> dict[str, str]:
    headers = sign_up(client, "admin@example.com")
    with Session(engine) as session:
        session.scalar(select(User).where(User.email == "admin@example.com")).role = ROLE_ADMIN
        session.commit()
    return headers


def post_texts(client: TestClient, headers: dict, offensive: int, kind: int) -> None:
    for index in range(offensive):
        body = {"text": f"insulte {index}", "script": "latin", "offensive": "offensive"}
        client.post("/history", json=body, headers=headers)
    for index in range(kind):
        body = {"text": f"gentil {index}", "script": "latin", "offensive": "non_offensive"}
        client.post("/history", json=body, headers=headers)


def user_id(client: TestClient, headers: dict) -> int:
    return client.get("/auth/me", headers=headers).json()["id"]


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/admin/overview"),
        ("get", "/admin/users"),
        ("get", "/admin/users/1"),
        ("post", "/admin/users/1/block"),
        ("post", "/admin/analyses/1/hide"),
        ("delete", "/admin/analyses/1"),
    ],
)
def test_admin_routes_are_closed_to_everyone_else(
    client: TestClient, sign_up, method: str, path: str
) -> None:
    assert client.request(method.upper(), path).status_code == 401
    headers = sign_up(client, "simple@example.com")
    assert client.request(method.upper(), path, headers=headers).status_code == 403


def test_users_with_many_offensive_texts_are_flagged_first(
    client: TestClient, admin: dict, sign_up
) -> None:
    calm = sign_up(client, "calme@example.com")
    rude = sign_up(client, "agressif@example.com")
    few = sign_up(client, "debutant@example.com")
    post_texts(client, calm, offensive=1, kind=9)  # 10 % : pas d'alerte
    post_texts(client, rude, offensive=4, kind=4)  # 50 % : alerte
    post_texts(client, few, offensive=2, kind=0)  # 100 % mais trop peu de textes

    users = client.get("/admin/users", headers=admin).json()
    by_email = {u["email"]: u for u in users}
    assert users[0]["email"] == "agressif@example.com"
    assert by_email["agressif@example.com"]["flagged"] is True
    assert by_email["agressif@example.com"]["offensive_share"] == 0.5
    assert by_email["calme@example.com"]["flagged"] is False
    assert by_email["debutant@example.com"]["flagged"] is False
    assert by_email["admin@example.com"]["total"] == 0


def test_overview_counts_everything(client: TestClient, admin: dict, sign_up) -> None:
    rude = sign_up(client, "agressif@example.com")
    post_texts(client, rude, offensive=4, kind=4)
    body = client.get("/admin/overview", headers=admin).json()
    assert body["users"] == 2
    assert body["flagged_users"] == 1
    assert body["analyses"] == 8
    assert body["offensive_analyses"] == 4
    assert body["blocked_users"] == 0
    assert body["flag_share"] == 0.3


def test_admin_reads_the_texts_of_a_user(client: TestClient, admin: dict, sign_up) -> None:
    rude = sign_up(client, "agressif@example.com")
    post_texts(client, rude, offensive=2, kind=1)
    detail = client.get(f"/admin/users/{user_id(client, rude)}", headers=admin).json()
    assert detail["user"]["email"] == "agressif@example.com"
    assert detail["analyses"]["total"] == 3
    assert detail["analyses"]["items"][0]["text"] == "gentil 0"  # le plus récent d'abord


def test_unknown_user_gives_404(client: TestClient, admin: dict) -> None:
    assert client.get("/admin/users/999", headers=admin).status_code == 404
    assert client.post("/admin/users/999/block", headers=admin).status_code == 404


def test_blocking_cuts_the_user_off_and_unblocking_restores_access(
    client: TestClient, admin: dict, sign_up
) -> None:
    rude = sign_up(client, "agressif@example.com")
    uid = user_id(client, rude)
    post_texts(client, rude, offensive=4, kind=4)
    blocked = client.post(f"/admin/users/{uid}/block", headers=admin).json()
    assert blocked["is_blocked"] is True
    assert client.get("/auth/me", headers=rude).status_code == 403
    assert (
        client.post("/history", json={"text": "x", "script": "latin"}, headers=rude).status_code
        == 403
    )

    client.post(f"/admin/users/{uid}/unblock", headers=admin)
    assert client.get("/auth/me", headers=rude).status_code == 200


def test_a_user_below_the_threshold_cannot_be_blocked(
    client: TestClient, admin: dict, sign_up
) -> None:
    calm = sign_up(client, "calme@example.com")
    post_texts(client, calm, offensive=1, kind=9)
    response = client.post(f"/admin/users/{user_id(client, calm)}/block", headers=admin)
    assert response.status_code == 409
    assert client.get("/auth/me", headers=calm).status_code == 200


def test_the_user_is_warned_once_the_threshold_is_reached(client: TestClient, sign_up) -> None:
    user = sign_up(client, "agressif@example.com")
    post_texts(client, user, offensive=1, kind=5)
    assert client.get("/auth/me", headers=user).json()["warned"] is False
    post_texts(client, user, offensive=4, kind=0)  # 5 sur 10 : seuil dépassé
    assert client.get("/auth/me", headers=user).json()["warned"] is True


def test_an_admin_cannot_be_blocked(client: TestClient, admin: dict) -> None:
    response = client.post(f"/admin/users/{user_id(client, admin)}/block", headers=admin)
    assert response.status_code == 400


def test_hiding_a_comment_marks_it_without_deleting_it(
    client: TestClient, admin: dict, sign_up
) -> None:
    rude = sign_up(client, "agressif@example.com")
    post_texts(client, rude, offensive=1, kind=0)
    item = client.get("/history", headers=rude).json()["items"][0]
    assert item["hidden"] is False

    assert client.post(f"/admin/analyses/{item['id']}/hide", headers=admin).json()["hidden"] is True
    assert client.get("/history", headers=rude).json()["items"][0]["hidden"] is True
    assert (
        client.post(f"/admin/analyses/{item['id']}/unhide", headers=admin).json()["hidden"] is False
    )


def test_admin_can_delete_a_comment_for_good(client: TestClient, admin: dict, sign_up) -> None:
    rude = sign_up(client, "agressif@example.com")
    post_texts(client, rude, offensive=1, kind=0)
    item_id = client.get("/history", headers=rude).json()["items"][0]["id"]
    assert client.delete(f"/admin/analyses/{item_id}", headers=admin).status_code == 204
    assert client.get("/history", headers=rude).json()["total"] == 0
    assert client.delete(f"/admin/analyses/{item_id}", headers=admin).status_code == 404


def test_user_history_list_search_and_delete_one(client: TestClient, sign_up) -> None:
    mine = sign_up(client, "salma@example.com")
    other = sign_up(client, "douae@example.com")
    for text in ("salam hbiba", "wach nta mzyan", "bonjour"):
        client.post("/history", json={"text": text, "script": "latin"}, headers=mine)
    client.post("/history", json={"text": "salam secret", "script": "latin"}, headers=other)

    page = client.get("/history?limit=2", headers=mine).json()
    assert page["total"] == 3 and len(page["items"]) == 2
    assert (
        client.get("/history?limit=2&offset=2", headers=mine).json()["items"][0]["text"]
        == "salam hbiba"
    )

    found = client.get("/history?q=SALAM", headers=mine).json()
    assert [item["text"] for item in found["items"]] == ["salam hbiba"]  # pas celui de Douae

    their_id = client.get("/history", headers=other).json()["items"][0]["id"]
    assert client.delete(f"/history/{their_id}", headers=mine).status_code == 404  # pas le sien
    my_id = page["items"][0]["id"]
    assert client.delete(f"/history/{my_id}", headers=mine).status_code == 204
    assert client.get("/history", headers=mine).json()["total"] == 2


def test_analysis_rows_belong_to_a_user(client: TestClient, engine, sign_up) -> None:
    headers = sign_up(client)
    client.post("/history", json={"text": "salam", "script": "latin"}, headers=headers)
    with Session(engine) as session:
        assert session.scalar(select(Analysis)).user_id == user_id(client, headers)
