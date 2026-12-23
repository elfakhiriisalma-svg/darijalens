"""Compare plusieurs variantes du modèle de sentiment sur les mêmes données.

Usage (depuis la racine du projet) :
    python ml/experiment_sentiment.py

Ne modifie rien : aucun modèle n'est enregistré. Affiche, pour chaque variante, le F1 macro
sur le test SANS emojis (la mesure à retenir), le F1 sur les textes courts (4 mots ou moins),
et la réponse à quelques phrases de contrôle.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "nlp"))

from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import f1_score  # noqa: E402
from sklearn.pipeline import FeatureUnion, Pipeline  # noqa: E402

from darijalens_nlp.offensive import clean_examples, preprocess, split_examples  # noqa: E402
from darijalens_nlp.sentiment import (  # noqa: E402
    has_emoji,
    load_myc_rows,
    without_emojis,
)

# (phrase, sentiment attendu : 1 = positif, 0 = négatif)
CHECKS = [
    ("hadchi khayb bzzaf", 0),
    ("khayb bzaf", 0),
    ("hadchi khayb", 0),
    ("ma3jbnich had lkhdma, khayba bzaf", 0),
    ("hadchi zwin bzaf", 1),
    ("3jbatni had tomobil", 1),
    ("lfilm zwin bzaf, choukran", 1),
    ("wa3er bzaf", 1),
    ("وااعر بزاف", 1),
    ("هادشي خايب بزاف", 0),
]


def make_pipeline(
    c: float,
    char_range: tuple[int, int] | None = (2, 5),
    char_min_df: int = 3,
    class_weight: str | None = None,
) -> Pipeline:
    parts = [
        (
            "word",
            TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=2, sublinear_tf=True),
        )
    ]
    if char_range is not None:
        parts.append(
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=char_range,
                    min_df=char_min_df,
                    sublinear_tf=True,
                ),
            )
        )
    return Pipeline(
        [
            ("features", FeatureUnion(parts)),
            (
                "classifier",
                LogisticRegression(
                    C=c, max_iter=1000, solver="liblinear", class_weight=class_weight
                ),
            ),
        ]
    )


VARIANTS = {
    "actuel (mots + lettres 2-5)": dict(c=4.0),
    "mots seulement": dict(c=4.0, char_range=None),
    "lettres 3-5, min_df 5": dict(c=4.0, char_range=(3, 5), char_min_df=5),
    "lettres 4-5, min_df 8": dict(c=4.0, char_range=(4, 5), char_min_df=8),
    "classes équilibrées": dict(c=4.0, class_weight="balanced"),
    "lettres 3-5 + équilibrées": dict(
        c=4.0, char_range=(3, 5), char_min_df=5, class_weight="balanced"
    ),
    "mots seulement + équilibrées": dict(c=4.0, char_range=None, class_weight="balanced"),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csv", type=Path, default=Path("data/raw/myc/DATA_RAW.csv"))
    args = parser.parse_args()

    examples, _ = clean_examples(load_myc_rows(args.csv))
    train, _validation, test = split_examples(examples)
    train_all = train + without_emojis([e for e in train if has_emoji(e.text)])
    test_clean = without_emojis(test)
    short = [e for e in test_clean if len(e.text.split()) <= 4]
    print(
        f"Test sans emojis : {len(test_clean)} textes, dont {len(short)} courts (4 mots ou moins)"
    )
    positives = sum(e.label for e in test_clean)
    print(f"Part de positifs dans ce test : {positives / len(test_clean):.0%}\n")

    for name, options in VARIANTS.items():
        model = make_pipeline(**options).fit(
            [e.text for e in train_all], [e.label for e in train_all]
        )

        def macro(items, model=model) -> float:
            predicted = model.predict([e.text for e in items])
            return f1_score([e.label for e in items], predicted, average="macro")

        print(f"== {name}")
        print(
            f"   F1 test sans emojis : {macro(test_clean):.3f} | textes courts : {macro(short):.3f}"
        )
        good = 0
        for text, expected in CHECKS:
            score = float(model.predict_proba([preprocess(text)])[0][1])
            ok = (score >= 0.5) == bool(expected)
            good += ok
            print(f"   {'OK ' if ok else 'ERR'} {score:.2f}  {text}")
        print(f"   Phrases de contrôle réussies : {good}/{len(CHECKS)}\n")


if __name__ == "__main__":
    main()
