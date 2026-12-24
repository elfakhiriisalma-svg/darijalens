"""Route de détection de langage offensant."""

from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status

from app.bert_models import BERT_NAME, SIMPLE_NAME, get_bert_offensive, is_latin
from app.config import get_settings
from app.schemas import AnalyzeRequest, ExplanationItem, OffensiveResponse
from darijalens_nlp.offensive import OffensiveClassifier
from darijalens_nlp.transformer import TransformerClassifier

router = APIRouter(tags=["analyse"])


@lru_cache
def _load_classifier(path: str) -> OffensiveClassifier:
    return OffensiveClassifier.load(Path(path))


def get_classifier() -> OffensiveClassifier:
    """Charge le modèle une seule fois. Répond 503 s'il n'a pas encore été entraîné."""
    path = get_settings().offensive_model_path
    if not Path(path).is_file():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modèle indisponible : lancez d'abord `python ml/train_offensive.py`.",
        )
    return _load_classifier(path)


@router.post("/offensive", response_model=OffensiveResponse)
def detect_offensive(
    request: AnalyzeRequest,
    simple: OffensiveClassifier = Depends(get_classifier),  # noqa: B008
    bert: TransformerClassifier | None = Depends(get_bert_offensive),  # noqa: B008
) -> OffensiveResponse:
    """Dit si un texte est offensant, avec un score et les éléments qui ont pesé."""
    settings = get_settings()
    use_bert = bert is not None and is_latin(request.text)
    classifier = bert if use_bert else simple
    prediction = classifier.predict(request.text)
    threshold = settings.offensive_bert_threshold if use_bert else settings.offensive_threshold
    label = int(prediction.score >= threshold)
    explanation = [
        ExplanationItem(feature=feature, weight=weight)
        for feature, weight in classifier.explain(request.text)
    ]
    return OffensiveResponse(
        label=label,
        name=classifier.label_names[label],
        score=prediction.score,
        threshold=threshold,
        model=BERT_NAME if use_bert else SIMPLE_NAME,
        explanation=explanation,
    )
