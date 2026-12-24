"""Outils communs aux tests de l'API : base en mémoire et utilisateurs de test."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.auth import get_current_user
from app.bert_models import get_bert_offensive, get_bert_sentiment
from app.db import Base, get_session
from app.main import app

PASSWORD = "motdepasse-solide"


@pytest.fixture
def password() -> str:
    return PASSWORD


@pytest.fixture
def real_auth() -> None:
    """À demander dans un test pour utiliser la vraie connexion (jeton) au lieu d'un faux compte."""


@pytest.fixture(autouse=True)
def fake_logged_in_user(request: pytest.FixtureRequest):
    """Par défaut, les tests de routes sont « connectés » : on ne teste pas la connexion."""
    if "real_auth" in request.fixturenames:
        yield
        return
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=1, role="user", is_blocked=False, email="test@example.com"
    )
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture(autouse=True)
def no_bert_by_default():
    """Les tests utilisent le modèle simple, même si les gros modèles DarijaBERT sont sur le PC."""
    app.dependency_overrides[get_bert_sentiment] = lambda: None
    app.dependency_overrides[get_bert_offensive] = lambda: None
    yield
    app.dependency_overrides.pop(get_bert_sentiment, None)
    app.dependency_overrides.pop(get_bert_offensive, None)


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def db_client(engine, real_auth):
    """Client dont la base est en mémoire, avec la vraie connexion."""

    def override():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override
    yield TestClient(app)
    app.dependency_overrides.pop(get_session, None)


@pytest.fixture
def sign_up():
    """Fonction qui crée un compte et retourne l'en-tête d'autorisation à joindre aux requêtes."""

    def _sign_up(client: TestClient, email: str = "salma@example.com") -> dict[str, str]:
        response = client.post(
            "/auth/register",
            json={"email": email, "password": PASSWORD, "first_name": "Salma", "last_name": "Test"},
        )
        assert response.status_code == 201, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _sign_up
