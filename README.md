# DarijaLens

Comprendre la **darija marocaine écrite** : en lettres arabes, en arabizi (lettres latines et chiffres) ou en mélange des deux.

Projet du module **IA générative textuelle** (EMSI Marrakech, groupe 4), encadré par **Zouhir El Amrani Abou Alasad**.

**Équipe :** Salma Elfakhiri, Douae Zikki, Hiba El Kadiri, Asmae Ezzandaouy.

## Vidéo de présentation

Dossier Google Drive contenant la vidéo (démonstration de l'application et explication de chaque membre) : https://drive.google.com/drive/folders/1ivsylbzN3-T39PizePacGM0B97WSAJwj

Contenu : démonstration de l'application, puis la partie de chaque membre (voir « Rôles » ci-dessous).

## Technologies utilisées

| Domaine | Technologies |
|---|---|
| Langages | Python 3.12, TypeScript |
| Service web | FastAPI, Uvicorn, Pydantic, SQLAlchemy |
| Base de données | SQLite (local), PostgreSQL 16 (Docker) |
| Authentification | JWT, hachage des mots de passe avec scrypt |
| Interface | React 18, Vite 5, TypeScript en mode strict |
| Modèles classiques | scikit-learn (TF-IDF, régression logistique), joblib |
| Modèles de langue | PyTorch, Hugging Face Transformers : DarijaBERT (sentiment et langage offensant), NLLB-200 distillé 600M (traduction) |
| Entraînement | Kaggle (GPU T4) pour le fine-tuning de DarijaBERT |
| Données | MYC (sentiment), DarLoad (langage offensant), DODa (translittération et traduction) |
| Tests et qualité | pytest, vitest, ruff, GitHub Actions |
| Conteneurs | Docker, Docker Compose |

## Rôles et responsabilités

| Membre | Rôle | Partie présentée dans la vidéo |
|---|---|---|
| Salma Elfakhiri | Conception et développement de l'application : modèles de langue, API, interface, tests et intégration continue | Analyse d'un texte (écriture, normalisation, translittération, sentiment, langage offensant, DarijaBERT, texte mixte), architecture, tests et intégration continue |
| Douae Zikki | Étude et explication des données et des modèles | Jeux de données, TF-IDF, DarijaBERT, comparaison des résultats |
| Asmae Ezzandaouy | Étude et explication de la traduction, de l'historique et du tableau de bord | Traduction, historique, tableau de bord |
| Hiba El Kadiri | Étude et explication de la gestion des comptes, du profil, de l'aide et de la modération | Comptes, profil, aide, administration, blocage et déblocage |

## Rapport

Le rapport complet du projet est fourni dans `Rapport_DarijaLens.pdf`.


## Aperçu

Connexion : un compte est obligatoire (prénom, nom, e-mail, mot de passe).

![Page de connexion](docs/images/login.png)

Analyse d'un texte : sentiment, langage offensant, mots qui ont pesé dans la décision.

![Analyse d'un texte en arabizi](docs/images/analyse.png)

Texte mixte : chaque partie (phrase, virgule, « walakin ») est jugée à part, et le verdict global devient « Mitigé » quand le texte contient du positif et du négatif.

![Analyse d'un texte mixte](docs/images/analyse-mixte.png)

Traduction vers le français, l'anglais, la darija en lettres arabes ou l'arabe standard.

![Traduction](docs/images/traduction.png)

Historique personnel : tous les textes analysés, avec recherche et suppression.

![Historique](docs/images/historique.png)

Tableau de bord : activité, répartition des résultats et performances des modèles.

![Tableau de bord](docs/images/dashboard.png)

## Ce que fait l'application

| Fonction | Description |
|---|---|
| Détection de l'écriture | Arabe, latin (arabizi), mixte ou inconnu |
| Normalisation | Nettoyage du texte, marqueurs pour les URL, e-mails, utilisateurs et téléphones |
| Transcription arabizi → arabe | Règles + dictionnaire appris sur le corpus DODa |
| Langage offensant | Offensant / non offensant, avec les mots qui ont pesé dans la décision |
| Sentiment | Positif / négatif, avec une zone « incertain » quand le modèle hésite. Un texte jugé offensant est toujours classé négatif |
| Analyse par parties | Un texte ponctué est coupé en parties jugées une à une ; verdict « Mitigé » si elles se contredisent |
| Traduction | Français, anglais, darija en lettres arabes, arabe standard |
| Comptes et rôles | Inscription et connexion ; rôles utilisateur et administrateur |
| Profil | Nom, photo, mot de passe, suppression du compte |
| Aide | Mode d'emploi, confidentialité, limites des modèles |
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
- **DarijaBERT** (`SI2M-Lab/DarijaBERT` et `SI2M-Lab/DarijaBERT-arabizi`), fine-tuné sur Kaggle (GPU) et comparé au modèle simple. **Dans l'API, DarijaBERT répond pour le texte en lettres latines (arabizi)** ; le texte en arabe ou mixte reste traité par le modèle simple. Le choix est affiché sous chaque résultat (« Modèle : … »).
- **NLLB** (`facebook/nllb-200-distilled-600M`) pour la traduction, avec la darija marocaine comme langue source.

## Résultats

| Tâche | F1 macro |
|---|---|
| Offensant (TF-IDF) | 0,855 (base « écriture seule » : 0,58) |
| Sentiment sans emojis (TF-IDF) | 0,829 |
| Sentiment DarijaBERT, latin (utilisé dans l'API) | 0,814 (modèle simple : 0,719) |
| Sentiment DarijaBERT, arabe | 0,865 (modèle simple : 0,845) |
| Sentiment DarijaBERT, mixte (64 textes) | 0,744 (modèle simple : 0,614) |
| Offensant DarijaBERT, latin (utilisé dans l'API) | 0,931 (modèle simple : 0,880) |
| Offensant DarijaBERT, arabe | 0,858 (modèle simple : 0,835) |
| Offensant DarijaBERT, mixte (75 textes) | 0,851 (modèle simple : 0,866) |

Les lignes « mixte » reposent sur très peu de textes : elles donnent une tendance, pas une mesure fiable.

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

Les deux modèles simples (`models/offensive.joblib` et `models/sentiment.joblib`, environ 10 Mo) sont dans le dépôt : l'application fonctionne donc directement après l'installation. Pour utiliser en plus DarijaBERT (arabizi), télécharger les deux dossiers de modèles (dans le même dossier Drive : https://drive.google.com/drive/folders/1ivsylbzN3-T39PizePacGM0B97WSAJwj), installer `pip install -r apps/api/requirements-bert.txt` et placer les deux modèles (environ 630 Mo chacun, non versionnés) dans `models/darijabert_sentiment_latin` et `models/darijabert_offensive_latin`. Sans eux, l'API répond avec le modèle simple. Les chemins se règlent dans `.env` (`BERT_SENTIMENT_LATIN_PATH`, `BERT_OFFENSIVE_LATIN_PATH`) ; au démarrage, l'API charge les deux modèles (1 à 2 minutes).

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
- **Offensant avec DarijaBERT** : le seuil de décision est 0,50, non calibré séparément (le modèle simple utilise 0,40).
- **Sentiment des textes offensants** : une règle ajoutée par-dessus les modèles classe en négatif tout texte jugé offensant ; ce n'est pas une amélioration du modèle de sentiment.
- **Textes mixtes** : un texte sans ponctuation ni « walakin » n'est pas coupé et n'a qu'un seul verdict.
- **Arabe et mixte** : ces textes restent traités par le modèle simple, moins fiable que DarijaBERT.
- **Genre en traduction** : NLLB met le masculin par défaut (« ma chérie » devient « mon chéri »).
- **Transcription** : les mots absents du dictionnaire passent par les règles, qui confondent des lettres proches (s = س ou ص).
- **Pas de classe « neutre »** dans le corpus de sentiment : la zone « incertain » en tient lieu.
- **Confidentialité** : l'historique garde les textes en entier et l'administrateur peut les lire ; l'inscription demande d'en prendre acte.
- **Sécurité** : pas de limitation du nombre d'essais de connexion, jeton gardé dans le navigateur (`localStorage`). Suffisant pour un projet de cours, à durcir avant une vraie mise en ligne.

## Améliorations prévues

Corpus annoté par nos soins (avec cas neutres et vraies négations), évaluation de la qualité de traduction.

## Données

- **DODa** : phrases darija alignées arabizi / arabe, utilisées pour le dictionnaire et l'évaluation de la transcription.
- **MYC** : corpus de commentaires YouTube en darija pour le sentiment (Jbel et al., 2023, arXiv:2303.15987).

## Licence

MIT.
