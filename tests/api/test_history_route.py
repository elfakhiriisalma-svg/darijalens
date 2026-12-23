"""Tests de l'historique et des statistiques personnels (base SQLite en mémoire)."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db import Analysis
from app.main import app


@pytest.fixture
def client(db_client: TestClient) -> TestClient:
    return db_client


@pytest.fixture
def headers(client: TestClient, sign_up) -> dict[str, str]:
    return sign_up(client)


def entry(**changes) -> dict:
    base = {
        "text": "3jebni had lfilm bzaf",
        "script": "latin",
        "sentiment": "positive",
        "sentiment_score": 0.9,
        "offensive": "non_offensive",
        "offensive_score": 0.1,
    }
    return {**base, **changes}


def test_history_requires_a_login(client: TestClient) -> None:
    assert client.post("/history", json=entry()).status_code == 401
    assert client.get("/stats").status_code == 401
    assert client.delete("/history").status_code == 401


def test_stats_of_an_empty_history(client: TestClient, headers: dict) -> None:
    body = client.get("/stats", headers=headers).json()
    assert body["total"] == 0
    assert body["sentiment"] == {"positive": 0, "negative": 0, "uncertain": 0}
    assert body["offensive"] == {"offensive": 0, "non_offensive": 0}
    assert body["scripts"] == {"arabic": 0, "latin": 0, "mixed": 0, "unknown": 0}
    assert len(body["daily"]) == 14
    assert sum(day["count"] for day in body["daily"]) == 0
    assert body["recent"] == []


def test_added_analyses_are_counted(client: TestClient, headers: dict) -> None:
    client.post("/history", json=entry(), headers=headers)
    client.post("/history", json=entry(sentiment="negative", sentiment_score=0.1), headers=headers)
    client.post(
        "/history",
        json=entry(text="خايب", script="arabic", sentiment="uncertain", offensive="offensive"),
        headers=headers,
    )
    body = client.get("/stats", headers=headers).json()
    assert body["total"] == 3
    assert body["sentiment"] == {"positive": 1, "negative": 1, "uncertain": 1}
    assert body["offensive"] == {"offensive": 1, "non_offensive": 2}
    assert body["scripts"]["latin"] == 2
    assert body["scripts"]["arabic"] == 1
    assert body["daily"][-1]["count"] == 3  # tout a été ajouté aujourd'hui
    assert body["recent"][0]["text"] == "خايب"  # la plus récente d'abord


def test_each_user_only_sees_their_own_history(client: TestClient, headers: dict, sign_up) -> None:
    other = sign_up(client, "douae@example.com")
    client.post("/history", json=entry(text="texte de Salma"), headers=headers)
    client.post("/history", json=entry(text="texte de Douae"), headers=other)

    mine = client.get("/stats", headers=headers).json()
    theirs = client.get("/stats", headers=other).json()
    assert mine["total"] == 1 and mine["recent"][0]["text"] == "texte de Salma"
    assert theirs["total"] == 1 and theirs["recent"][0]["text"] == "texte de Douae"


def test_clearing_history_only_clears_your_own(client: TestClient, headers: dict, sign_up) -> None:
    other = sign_up(client, "douae@example.com")
    client.post("/history", json=entry(), headers=headers)
    client.post("/history", json=entry(), headers=other)
    assert client.delete("/history", headers=headers).status_code == 204
    assert client.get("/stats", headers=headers).json()["total"] == 0
    assert client.get("/stats", headers=other).json()["total"] == 1


def test_a_model_that_was_unavailable_is_stored_as_missing(
    client: TestClient, headers: dict
) -> None:
    response = client.post("/history", json={"text": "salam", "script": "latin"}, headers=headers)
    assert response.status_code == 201
    row = client.get("/stats", headers=headers).json()["recent"][0]
    assert row["sentiment"] is None
    assert row["offensive"] is None


def test_the_whole_text_is_kept(client: TestClient, headers: dict) -> None:
    client.post("/history", json=entry(text="a" * 1000), headers=headers)
    assert len(client.get("/stats", headers=headers).json()["recent"][0]["text"]) == 1000


def test_recent_list_is_limited_to_ten(client: TestClient, headers: dict) -> None:
    for index in range(12):
        client.post("/history", json=entry(text=f"texte {index}"), headers=headers)
    recent = client.get("/stats", headers=headers).json()["recent"]
    assert len(recent) == 10
    assert recent[0]["text"] == "texte 11"


def test_old_analyses_fall_outside_the_chart_but_stay_in_totals(
    client: TestClient, headers: dict, engine
) -> None:
    user_id = client.get("/auth/me", headers=headers).json()["id"]
    with Session(engine) as session:
        old = datetime.now(UTC) - timedelta(days=40)
        session.add(Analysis(user_id=user_id, text="ancien", script="latin", created_at=old))
        session.commit()
    body = client.get("/stats?days=7", headers=headers).json()
    assert body["total"] == 1
    assert len(body["daily"]) == 7
    assert sum(day["count"] for day in body["daily"]) == 0


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"text": "", "script": "latin"},
        {"text": "salam", "script": "klingon"},
        {"text": "salam", "script": "latin", "sentiment": "joyful"},
        {"text": "salam", "script": "latin", "sentiment_score": 1.5},
    ],
)
def test_history_rejects_invalid_entries(client: TestClient, headers: dict, payload: dict) -> None:
    assert client.post("/history", json=payload, headers=headers).status_code == 422


@pytest.mark.parametrize("days", [0, 91])
def test_stats_rejects_a_silly_number_of_days(client: TestClient, headers: dict, days: int) -> None:
    assert client.get(f"/stats?days={days}", headers=headers).status_code == 422


def test_unreachable_database_gives_a_clear_503(monkeypatch, real_auth) -> None:
    def broken():
        raise OperationalError("SELECT 1", {}, Exception("connexion refusée"))

    monkeypatch.setattr("app.db.get_engine", broken)
    response = TestClient(app).get("/stats")
    assert response.status_code == 503
    assert "docker compose up -d db" in response.json()["detail"]
