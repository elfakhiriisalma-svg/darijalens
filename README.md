# DarijaLens

Comprendre la **darija marocaine écrite** : en lettres arabes, en arabizi (lettres latines et chiffres) ou en mélange des deux.

Projet de Traitement Automatique du Langage (TAL) réalisé par **Salma Elfakhiri** et **Douae Zikki**.

## Aperçu

Analyse d'un texte : sentiment, langage offensant, traduction.

![Analyse d'un texte en arabizi](docs/images/interface.png)

Tableau de bord : activité, répartition des résultats et performances des modèles.

![Tableau de bord](docs/images/dashboard.png)

## Ce que fait l'application

| Fonction | Description |
|---|---|
| Détection de l'écriture | Arabe, latin (arabizi), mixte ou inconnu |
| Normalisation | Nettoyage du texte, marqueurs pour les URL, e-mails, utilisateurs et téléphones |
| Transcription arabizi → arabe | Règles + dictionnaire appris sur le corpus DODa |
| Langage offensant | Offensant / non offensant, avec les mots qui ont pesé dans la décision |
| Sentiment | Positif / négatif, avec une zone « incertain » quand le modèle hésite |
| Traduction | Français, anglais, darija en lettres arabes, arabe standard |
| Historique et tableau de bord | Statistiques d'usage et performances des modèles |

## Architecture

```
apps/api        API FastAPI (backend)
apps/web        Interface React + TypeScript (Vite)
packages/nlp    Bibliothèque de TAL `darijalens_nlp`, indépendante du web
ml              Scripts d'entraînement, d'évaluation et rapports de résultats
data            Données (non versionnées)
models          Modèles entraînés (non versionnés)
tests           Tests automatiques (API et TAL)
docs            Documentation
```

### Comment une requête circule

```mermaid
flowchart LR
    U[Utilisateur] --> W[Interface React]
    W -->|texte| A[API FastAPI]
    A --> N[Détection de l'écriture<br/>et normalisation]
    N --> T[Transcription<br/>arabizi vers arabe]
    T --> S[Sentiment<br/>TF-IDF + régression]
    T --> O[Langage offensant<br/>TF-IDF + régression]
    T --> R[Traduction<br/>NLLB]
    S --> A
    O --> A
    R --> A
    A -->|texte tronqué à 300 caractères| D[(Base de données<br/>historique)]
    A -->|résultats| W
    D -->|statistiques| W
```

## Modèles

- **TF-IDF + régression logistique** pour l'offensant et le sentiment. Deux représentations combinées : les mots (1 à 2 mots) et les suites de lettres (2 à 5), utiles avec les fautes et l'arabizi.
- **DarijaBERT** (`SI2M-Lab/DarijaBERT` et `SI2M-Lab/DarijaBERT-arabizi`), fine-tuné sur Kaggle et comparé au modèle simple.
- **NLLB** (`facebook/nllb-200-distilled-600M`) pour la traduction, avec la darija marocaine comme langue source.

## Résultats

| Tâche | F1 macro |
|---|---|
| Offensant (TF-IDF) | 0,855 (base « écriture seule » : 0,58) |
| Sentiment sans emojis (TF-IDF) | 0,829 |
| Sentiment DarijaBERT, arabe | 0,861 (modèle simple : 0,845) |
| Sentiment DarijaBERT, latin | 0,811 (modèle simple : 0,719) |
| Sentiment DarijaBERT, mixte | 0,671 (modèle simple : 0,614) |

Transcription arabizi → arabe, mesurée sur des phrases jamais utilisées pour construire le dictionnaire :

| | Règles seules | Avec dictionnaire |
|---|---|---|
| Erreur par caractère | 11,1 % | **7,1 %** |
| Phrases parfaites | 21,8 % | **38,5 %** |
| Mots faux | 32,9 % | **19,7 %** |

Le score de sentiment est mesuré **sans emojis** : dans le corpus MYC, presque tous les textes sans emoji sont négatifs, donc les emojis gonflent le score (0,917 avec, 0,829 sans). Détails dans `ml/reports/`.

## Lancer le projet

Prérequis : Git, Python 3.12, Node.js, Docker Desktop (facultatif).

### Avec Docker (API + base PostgreSQL)

```
copy .env.example .env
docker compose up --build
```

Remplacer `change-me` par un mot de passe dans `.env`. Puis :
- http://localhost:8000/health : le serveur tourne
- http://localhost:8000/ready : le serveur et la base répondent
- http://localhost:8000/docs : documentation interactive de l'API

### Sans Docker

```
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r apps/api/requirements-dev.txt

$env:PYTHONPATH = "packages\nlp"
$env:DATABASE_URL = "sqlite:///darijalens.db"
uvicorn app.main:app --app-dir apps\api --reload
```

Pour la traduction, installer en plus `pip install -r apps/api/requirements-translation.txt` (torch, transformers, sentencepiece). Le modèle NLLB se télécharge au premier appel.

### Interface web

```
cd apps/web
copy .env.example .env
npm install
npm run dev
```

Ouvrir http://localhost:5173 (l'API doit tourner sur le port 8000).

## Entraîner les modèles

Les données ne sont pas dans le dépôt. Placer MYC dans `data/raw/myc/` et DODa dans `data/raw/doda/`, puis, depuis la racine :

```
python ml/train_offensive.py
python ml/train_sentiment.py
python ml/build_lexicon.py
python ml/evaluate_transliteration.py --holdout
```

Le fine-tuning de DarijaBERT se fait sur Kaggle avec `ml/finetune_darijabert.py`.

## Tests et qualité

```
ruff check .
pytest
cd apps/web && npm test
```

L'intégration continue (GitHub Actions) lance ruff et pytest pour l'API, puis les tests et le build de l'interface.

## Limites connues

- **Négation** : une phrase comme « ما عجبنيش » est mal comprise par le modèle simple ; DarijaBERT fait mieux sans être parfait.
- **Genre en traduction** : NLLB met le masculin par défaut (« ma chérie » devient « mon chéri »).
- **Transcription** : les mots absents du dictionnaire passent par les règles, qui confondent des lettres proches (s = س ou ص).
- **Pas de classe « neutre »** dans le corpus de sentiment : la zone « incertain » en tient lieu.
- **Confidentialité** : l'historique ne garde que les 300 premiers caractères de chaque texte.

## Améliorations prévues

Connexion avec rôles utilisateur et administrateur, intégration de DarijaBERT dans l'API, corpus annoté par nos soins (avec cas neutres et vraies négations), évaluation de la qualité de traduction.

## Données

- **DODa** : phrases darija alignées arabizi / arabe, utilisées pour le dictionnaire et l'évaluation de la transcription.
- **MYC** : corpus de commentaires YouTube en darija pour le sentiment (Jbel et al., 2023, arXiv:2303.15987).

## Licence

MIT.
