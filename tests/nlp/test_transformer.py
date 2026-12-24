"""Test de TransformerClassifier avec un minuscule BERT fabriqué sur place (sans téléchargement).

Ignoré automatiquement si `torch` ou `transformers` ne sont pas installés (cas de la CI).
"""

import pytest

pytest.importorskip("torch")
pytest.importorskip("transformers")

from transformers import BertConfig, BertForSequenceClassification, BertTokenizerFast  # noqa: E402

from darijalens_nlp.transformer import TransformerClassifier  # noqa: E402

VOCAB = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "zwin", "khayb", "bzaf", "bravo"]


@pytest.fixture
def classifier(tmp_path) -> TransformerClassifier:
    (tmp_path / "vocab.txt").write_text("\n".join(VOCAB), encoding="utf-8")
    tokenizer = BertTokenizerFast(vocab_file=str(tmp_path / "vocab.txt"))
    config = BertConfig(
        vocab_size=len(VOCAB),
        hidden_size=16,
        num_hidden_layers=1,
        num_attention_heads=2,
        intermediate_size=32,
        num_labels=2,
    )
    BertForSequenceClassification(config).save_pretrained(tmp_path)
    tokenizer.save_pretrained(tmp_path)
    return TransformerClassifier.load(tmp_path, {0: "negative", 1: "positive"})


def test_predict_returns_a_probability(classifier: TransformerClassifier) -> None:
    prediction = classifier.predict("zwin bzaf")
    assert 0 <= prediction.score <= 1
    assert prediction.name == ("positive" if prediction.score >= 0.5 else "negative")


def test_explain_gives_one_weight_per_word(classifier: TransformerClassifier) -> None:
    words = [word for word, _ in classifier.explain("zwin bzaf bravo", top_k=10)]
    assert sorted(words) == ["bravo", "bzaf", "zwin"]


def test_explain_handles_empty_text(classifier: TransformerClassifier) -> None:
    assert classifier.explain("") == []
