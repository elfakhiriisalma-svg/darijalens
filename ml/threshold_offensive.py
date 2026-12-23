"""Cherche le seuil de décision du détecteur offensant, sans afficher aucun texte.

Usage (depuis la racine du projet) :
    python ml/threshold_offensive.py

Le seuil actuel est 0,50 : un texte est « offensant » si son score dépasse 0,50. Descendre ce
seuil détecte plus de textes offensants (rappel plus haut) mais en signale aussi plus à tort
(précision plus basse). Ici, l'administrateur relit avant de bloquer : manquer un texte offensant
coûte plus cher qu'en signaler un de trop.

Le seuil est choisi sur la VALIDATION ; le TEST ne sert qu'à vérifier le choix. Rien n'est
enregistré.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "nlp"))

from sklearn.metrics import precision_recall_fscore_support  # noqa: E402

from darijalens_nlp.offensive import (  # noqa: E402
    OffensiveClassifier,
    clean_examples,
    load_rows,
    split_examples,
)

THRESHOLDS = [0.30, 0.35, 0.40, 0.45, 0.50, 0.55]


def table(classifier: OffensiveClassifier, examples, title: str) -> dict[float, float]:
    scores = classifier.pipeline.predict_proba([e.text for e in examples])[:, 1]
    truth = [e.label for e in examples]
    print(f"\n{title} ({len(examples)} textes)")
    print("  seuil | précision | rappel | F1 offensant | F1 macro")
    macro_by_threshold: dict[float, float] = {}
    for threshold in THRESHOLDS:
        predicted = [int(s >= threshold) for s in scores]
        p, r, f, _ = precision_recall_fscore_support(
            truth, predicted, labels=[0, 1], zero_division=0
        )
        macro = float(f.mean())
        macro_by_threshold[threshold] = macro
        print(
            f"  {threshold:.2f}  |   {p[1]:.3f}   | {r[1]:.3f}  |    {f[1]:.3f}     | {macro:.3f}"
        )
    return macro_by_threshold


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csv", type=Path, default=Path("data/raw/offensive/DarLoad_Dataset.csv"))
    parser.add_argument("--model", type=Path, default=Path("models/offensive.joblib"))
    args = parser.parse_args()

    examples, _ = clean_examples(load_rows(args.csv))
    _train, validation, test = split_examples(examples)
    classifier = OffensiveClassifier.load(args.model)
    table(classifier, validation, "VALIDATION")
    table(classifier, test, "TEST")


if __name__ == "__main__":
    main()
