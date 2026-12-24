"""Choix du modèle : DarijaBERT pour l'arabizi s'il est disponible, sinon le modèle simple."""

import pytest
from fastapi.testclient import TestClient

from app.bert_models import BERT_NAME, SIMPLE_NAME, get_bert_offensive, get_bert_sentiment
from app.main import app
from app.offensive import get_classifier
from app.sentiment import get_sentiment_classifier
from darijalens_nlp.offensive import Example, OffensiveClassifier, Prediction, build_pipeline
from darijalens_nlp.sentiment import SentimentClassifier


class FakeBert:
    """Remplace TransformerClassifier : renvoie toujours le même score."""

    def __init__(self, score: float, names: dict[int, str]) -> None:
        self.score = score
        self.label_names = names

    def predict(self, text: str) -> Prediction:
        label = int(self.score >= 0.5)
        return Prediction(label=label, name=self.label_names[label], score=self.score)

    def explain(self, text: str, top_k: int = 5) -> list[tuple[str, float]]:
        return [("mot", 1.5)]


def _toy(cls, good: str, bad: str):
    data = [Example(f"{good} numero{i}", 1, "latin") for i in range(30)]
    data += [Example(f"{bad} numero{i}", 0, "latin") for i in range(30)]
    return cls(build_pipeline().fit([e.text for e in data], [e.label for e in data]))


@pytest.fixture
def client():
    app.dependency_overrides[get_sentiment_classifier] = lambda: _toy(
        SentimentClassifier, "zwin", "khayb"
    )
    app.dependency_overrides[get_classifier] = lambda: _toy(OffensiveClassifier, "hmar", "salam")
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_without_bert_the_simple_model_answers(client: TestClient) -> None:
    app.dependency_overrides[get_bert_sentiment] = lambda: None
    app.dependency_overrides[get_bert_offensive] = lambda: None
    assert client.post("/sentiment", json={"text": "zwin bzaf"}).json()["model"] == SIMPLE_NAME
    assert client.post("/offensive", json={"text": "salam"}).json()["model"] == SIMPLE_NAME


def test_latin_text_goes_to_bert_and_uses_its_threshold(client: TestClient) -> None:
    app.dependency_overrides[get_bert_sentiment] = lambda: FakeBert(
        0.9, {0: "negative", 1: "positive"}
    )
    app.dependency_overrides[get_bert_offensive] = lambda: FakeBert(
        0.45, {0: "non_offensive", 1: "offensive"}
    )
    sentiment = client.post("/sentiment", json={"text": "zwin bzaf"}).json()
    assert sentiment["model"] == BERT_NAME
    assert sentiment["name"] == "positive"
    offensive = client.post("/offensive", json={"text": "salam"}).json()
    assert offensive["model"] == BERT_NAME
    assert offensive["threshold"] == 0.5
    assert offensive["name"] == "non_offensive"  # 0,45 est sous le seuil 0,50 de DarijaBERT


def test_arabic_text_stays_on_the_simple_model(client: TestClient) -> None:
    app.dependency_overrides[get_bert_sentiment] = lambda: FakeBert(
        0.9, {0: "negative", 1: "positive"}
    )
    app.dependency_overrides[get_bert_offensive] = lambda: FakeBert(
        0.9, {0: "non_offensive", 1: "offensive"}
    )
    assert client.post("/sentiment", json={"text": "زوين بزاف"}).json()["model"] == SIMPLE_NAME
    assert client.post("/offensive", json={"text": "سلام"}).json()["model"] == SIMPLE_NAME
