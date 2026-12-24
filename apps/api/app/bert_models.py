"""Chargement (optionnel) des modèles DarijaBERT et choix du modèle selon l'écriture du texte.

Règle : texte en lettres latines (arabizi) et modèle DarijaBERT disponible -> DarijaBERT.
Tout le reste (arabe, mixte, modèle absent, `torch` non installé) -> modèle simple.
"""

import logging
import threading
from functools import lru_cache
from pathlib import Path

from app.config import get_settings
from darijalens_nlp.offensive import LABEL_NAMES
from darijalens_nlp.script import Script, detect_script
from darijalens_nlp.sentiment import SENTIMENT_NAMES
from darijalens_nlp.transformer import TransformerClassifier

logger = logging.getLogger(__name__)

# Deux requêtes (sentiment + offensant) arrivent en même temps à la première analyse :
# sans verrou, `transformers` peut échouer à se charger dans les deux threads à la fois.
_load_lock = threading.Lock()

BERT_NAME = "DarijaBERT (arabizi)"
SIMPLE_NAME = "Modèle simple (TF-IDF)"


@lru_cache
def _load(path: str, kind: str) -> TransformerClassifier | None:
    with _load_lock:
        return _load_unlocked(path, kind)


def _load_unlocked(path: str, kind: str) -> TransformerClassifier | None:
    if not Path(path).is_dir():
        return None
    names = SENTIMENT_NAMES if kind == "sentiment" else LABEL_NAMES
    try:
        return TransformerClassifier.load(Path(path), names)
    except ImportError:
        logger.warning("torch/transformers absents : %s ignoré, modèle simple utilisé.", path)
    except Exception:  # un modèle abîmé ne doit pas empêcher l'API de répondre
        logger.exception("Impossible de charger %s : modèle simple utilisé.", path)
    return None


def get_bert_sentiment() -> TransformerClassifier | None:
    return _load(get_settings().bert_sentiment_latin_path, "sentiment")


def get_bert_offensive() -> TransformerClassifier | None:
    return _load(get_settings().bert_offensive_latin_path, "offensive")


def is_latin(text: str) -> bool:
    return detect_script(text).script == Script.LATIN


def preload() -> None:
    """Charge les modèles au démarrage de l'API (l'un après l'autre) : la 1re analyse est rapide."""
    get_bert_sentiment()
    get_bert_offensive()
