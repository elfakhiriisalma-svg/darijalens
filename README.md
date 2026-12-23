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
| Comptes et rôles | Inscription et connexion ; rôles utilisateur et administrateur |
| Historique et tableau de bord | Historique personnel complet, statistiques d'usage et performances des modèles |
| Administration | L'administrateur surveille les comptes, lit leurs textes, bloque un commentaire ou un compte |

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

### Comptes et administrateur

Tout passe par une connexion. Les mots de passe sont hachés (scrypt) et la connexion utilise un jeton signé (JWT). Le premier administrateur est créé au démarrage de l'API avec trois variables, à mettre dans `.env` (non versionné) :

```
SECRET_KEY=une-longue-suite-de-caracteres-au-hasard
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=un-mot-de-passe-solide
```

L'inscription demande le prénom, le nom, l'e-mail et un mot de passe ; le nom s'affiche en haut de chaque page.

Un compte est **signalé** quand 30 % ou plus de ses textes (au moins 10) sont jugés offensants. À ce moment-là :

- l'utilisateur voit un **avertissement** : il peut être bloqué s'il continue ;
- l'administrateur voit le compte signalé et seul alors le bouton **Bloquer le compte** apparaît (l'API refuse aussi un blocage avant le seuil).

Il n'y a pas de blocage automatique : le modèle se trompe parfois, la décision reste à l'administrateur. Un compte bloqué est renvoyé à la page de connexion (au plus 20 secondes plus tard) avec le message « Votre compte a été bloqué par l'administrateur ».

Si vous venez d'une ancienne version, supprimez `darijalens.db` (ou `docker compose down -v`) : la structure de la base a changé.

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
- **Langage offensant** : le modèle simple (F1 macro 0,855) rate encore une partie des textes offensants, surtout les phrases très courtes. Le seuil de décision est fixé à 0,40 au lieu de 0,50 : sur le test, le rappel passe de 0,81 à 0,86 pour 0,011 de F1 macro perdu. L'administrateur relit toujours avant de bloquer.
- **Genre en traduction** : NLLB met le masculin par défaut (« ma chérie » devient « mon chéri »).
- **Transcription** : les mots absents du dictionnaire passent par les règles, qui confondent des lettres proches (s = س ou ص).
- **Pas de classe « neutre »** dans le corpus de sentiment : la zone « incertain » en tient lieu.
- **Confidentialité** : l'historique garde les textes en entier et l'administrateur peut les lire ; l'inscription demande d'en prendre acte.
- **Sécurité** : pas de limitation du nombre d'essais de connexion, jeton gardé dans le navigateur (`localStorage`). Suffisant pour un projet de cours, à durcir avant une vraie mise en ligne.

## Améliorations prévues

Intégration de DarijaBERT dans l'API, corpus annoté par nos soins (avec cas neutres et vraies négations), évaluation de la qualité de traduction.

## Données

- **DODa** : phrases darija alignées arabizi / arabe, utilisées pour le dictionnaire et l'évaluation de la transcription.
- **MYC** : corpus de commentaires YouTube en darija pour le sentiment (Jbel et al., 2023, arXiv:2303.15987).

## Licence

MIT.
