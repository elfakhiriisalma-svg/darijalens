"""Configuration de l'application, lue depuis les variables d'environnement."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Paramètres de l'API. Les valeurs viennent du fichier .env ou de l'environnement."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "DarijaLens API"
    app_version: str = "0.1.0"
    database_url: str = "postgresql+psycopg://darijalens:change-me@db:5432/darijalens"
    offensive_model_path: str = "models/offensive.joblib"
    # Un texte est « offensant » si son score atteint ce seuil. 0,40 plutôt que 0,50 : le modèle
    # en rate moins (rappel plus haut) et l'administrateur relit avant de bloquer. Choisi sur
    # la validation avec `python ml/threshold_offensive.py`.
    offensive_threshold: float = 0.40
    # DarijaBERT (arabizi) : plus précis que le modèle simple sur les textes en lettres latines.
    # Utilisé seulement si le dossier existe et si `torch` et `transformers` sont installés ;
    # sinon l'API retombe sur le modèle simple. Son seuil est 0,50 (le score est mieux calibré).
    bert_sentiment_latin_path: str = "models/darijabert_sentiment_latin"
    bert_offensive_latin_path: str = "models/darijabert_offensive_latin"
    offensive_bert_threshold: float = 0.50
    sentiment_model_path: str = "models/sentiment.joblib"
    # Adresses autorisées à appeler l'API depuis un navigateur (séparées par des virgules).
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    translation_model: str = "facebook/nllb-200-distilled-600M"
    # Entre ces deux scores, le modèle hésite : on répond « uncertain » au lieu de forcer un choix.
    sentiment_uncertain_low: float = 0.4
    sentiment_uncertain_high: float = 0.6
    # Clé qui signe les jetons de connexion. À changer absolument hors de votre ordinateur.
    secret_key: str = "dev-secret-change-me-only-for-local-use"
    access_token_minutes: int = 720
    # Si les deux sont renseignés, ce compte administrateur est créé au démarrage s'il manque.
    # Un compte est signalé à l'administrateur quand cette part de ses textes (au moins
    # `flag_min_texts` textes) est jugée offensante. Le modèle se trompe parfois : c'est un
    # signal, jamais un blocage automatique.
    flag_offensive_share: float = 0.3
    flag_min_texts: int = 10
    admin_email: str = ""
    admin_first_name: str = "Admin"
    admin_last_name: str = "DarijaLens"
    admin_password: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Retourne une seule instance des paramètres (mise en cache)."""
    return Settings()
