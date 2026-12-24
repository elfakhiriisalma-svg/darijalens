"""Classifieur DarijaBERT : même interface que les modèles simples (TF-IDF).

Le modèle est un DarijaBERT affiné (fine-tuning) sur Kaggle avec `ml/finetune_darijabert.py`
puis enregistré dans un dossier (config.json, model.safetensors, tokenizer...).
`torch` et `transformers` ne sont importés qu'au chargement du modèle : le reste de la
bibliothèque marche sans eux.

Le score est la probabilité de la classe 1 (offensant, ou positif), comme pour le modèle
simple. L'explication se fait par occlusion : on retire chaque mot à tour de rôle et on mesure
de combien la décision bouge. Un poids positif pousse vers la classe 1.
"""

from __future__ import annotations

import math
from pathlib import Path

from darijalens_nlp.offensive import Prediction, preprocess

MAX_LENGTH = 128
MAX_EXPLAINED_WORDS = 40  # au-delà, l'explication n'est pas calculée (trop de passes du modèle)


class TransformerClassifier:
    """Modèle BERT de classification à deux classes, prêt à servir des prédictions."""

    def __init__(self, tokenizer, model, label_names: dict[int, str]) -> None:
        self.tokenizer = tokenizer
        self.model = model
        self.label_names = label_names

    @classmethod
    def load(cls, path: Path, label_names: dict[int, str]) -> TransformerClassifier:
        import torch  # noqa: F401  (échoue clairement si torch n'est pas installé)
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(str(path))
        model = AutoModelForSequenceClassification.from_pretrained(str(path))
        model.eval()
        return cls(tokenizer, model, label_names)

    def _margins(self, texts: list[str]) -> list[float]:
        """Pour chaque texte : logit(classe 1) - logit(classe 0). Le score vaut sigmoïde(marge)."""
        import torch

        batch = self.tokenizer(
            texts, truncation=True, max_length=MAX_LENGTH, padding=True, return_tensors="pt"
        )
        with torch.inference_mode():
            logits = self.model(**batch).logits
        return (logits[:, 1] - logits[:, 0]).tolist()

    def predict(self, text: str) -> Prediction:
        margin = self._margins([preprocess(text)])[0]
        score = 1.0 / (1.0 + math.exp(-margin))
        label = int(score >= 0.5)
        return Prediction(label=label, name=self.label_names[label], score=score)

    def explain(self, text: str, top_k: int = 5) -> list[tuple[str, float]]:
        """Mots qui ont le plus pesé (retrait d'un mot à la fois)."""
        words = preprocess(text).split()
        if not words or len(words) > MAX_EXPLAINED_WORDS:
            return []
        variants = [" ".join(words)] + [
            " ".join(words[:i] + words[i + 1 :]) for i in range(len(words))
        ]
        margins = self._margins(variants)
        pairs = [(word, margins[0] - margins[i + 1]) for i, word in enumerate(words)]
        pairs.sort(key=lambda pair: abs(pair[1]), reverse=True)
        return pairs[:top_k]
