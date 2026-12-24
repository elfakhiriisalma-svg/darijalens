"""Prépare le dossier à envoyer sur Kaggle pour entraîner DarijaBERT.

Usage (depuis la racine du projet) :
    python ml/make_kaggle_dataset.py

Crée `darijalens-kaggle-v2.zip` à côté du dossier du projet (hors de Git) avec :
  - notre bibliothèque `darijalens_nlp` à jour,
  - le corpus MYC (sentiment) et le corpus DarLoad (langage offensant),
  - nos phrases courtes `short_reviews.csv`,
  - le script d'entraînement `finetune_darijabert.py`.
"""

from __future__ import annotations

import argparse
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT.parent / "darijalens-kaggle-v2")
    args = parser.parse_args()

    needed = {
        "myc/DATA_RAW.csv": ROOT / "data/raw/myc/DATA_RAW.csv",
        "offensive/DarLoad_Dataset.csv": ROOT / "data/raw/offensive/DarLoad_Dataset.csv",
        "own/short_reviews.csv": ROOT / "ml/data/short_reviews.csv",
        "finetune_darijabert.py": ROOT / "ml/finetune_darijabert.py",
    }
    missing = [str(path) for path in needed.values() if not path.is_file()]
    if missing:
        raise SystemExit("Fichiers introuvables :\n  " + "\n  ".join(missing))

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "darijalens-kaggle-v2"
        shutil.copytree(
            ROOT / "packages/nlp/darijalens_nlp",
            folder / "darijalens_nlp",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        for name, source in needed.items():
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        archive = shutil.make_archive(str(args.out), "zip", tmp, "darijalens-kaggle-v2")

    size = Path(archive).stat().st_size / 1_000_000
    print(f"Fichier créé : {archive} ({size:.1f} Mo)")


if __name__ == "__main__":
    main()
