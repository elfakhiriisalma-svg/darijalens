"""Formats des données échangées avec l'API."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

MAX_TEXT_LENGTH = 5000


class AnalyzeRequest(BaseModel):
    """Texte à analyser."""

    text: str = Field(
        min_length=1,
        max_length=MAX_TEXT_LENGTH,
        description="Texte en darija (arabe, arabizi ou mélange).",
        examples=["Wach NTA mzyaaaan!!!"],
    )


class AnalyzeResponse(BaseModel):
    """Résultat de l'analyse d'un texte."""

    script: str = Field(description="Écriture détectée : arabic, latin, mixed ou unknown.")
    arabic_letters: int = Field(description="Nombre de lettres arabes.")
    latin_letters: int = Field(description="Nombre de lettres latines.")
    normalized_text: str = Field(description="Texte nettoyé.")
    arabic_text: str = Field(description="Texte nettoyé, avec les mots latins transcrits en arabe.")


class ExplanationItem(BaseModel):
    """Un élément du texte qui a pesé dans la décision."""

    feature: str = Field(description="Mot ou suite de lettres.")
    weight: float = Field(
        description="Positif : pousse vers offensant. Négatif : vers non offensant."
    )


class OffensiveResponse(BaseModel):
    """Résultat de la détection de langage offensant."""

    label: int = Field(description="1 si offensant, 0 sinon.")
    name: str = Field(description="offensive ou non_offensive.")
    score: float = Field(ge=0, le=1, description="Probabilité estimée d'être offensant.")
    threshold: float = Field(
        ge=0, le=1, description="Seuil : le texte est offensant si le score l'atteint."
    )
    model: str = Field(default="", description="Modèle qui a répondu.")
    explanation: list[ExplanationItem] = Field(description="Éléments qui ont le plus pesé.")


class SentimentResponse(BaseModel):
    """Résultat de l'analyse de sentiment."""

    label: int = Field(description="1 si positif, 0 si négatif, 2 si le modèle hésite.")
    name: str = Field(description="positive, negative ou uncertain (score proche de 0,5).")
    score: float = Field(ge=0, le=1, description="Probabilité estimée d'être positif.")
    model: str = Field(default="", description="Modèle qui a répondu.")
    explanation: list[ExplanationItem] = Field(description="Éléments qui ont le plus pesé.")


class TranslateRequest(BaseModel):
    """Texte à traduire."""

    text: str = Field(
        min_length=1,
        max_length=MAX_TEXT_LENGTH,
        description="Texte en darija (arabe, arabizi ou mélange).",
        examples=["شحال هاد الطوموبيل؟"],
    )
    targets: list[Literal["fr", "en", "ar", "msa"]] = Field(
        default=["fr", "en", "ar"],
        min_length=1,
        description=(
            "Cibles : fr, en, ar (la darija en lettres arabes, sans traduction) et msa "
            "(traduction en arabe standard). Par défaut : fr, en et ar."
        ),
    )


class TranslateResponse(BaseModel):
    """Résultat de la traduction."""

    translations: dict[str, str] = Field(description="Traduction pour chaque langue demandée.")
    source_used: str = Field(description="Texte réellement envoyé au modèle (nettoyé).")
    transliterated: bool = Field(description="Vrai si de l'arabizi a été transcrit en arabe.")


class HistoryEntry(BaseModel):
    """Ce que l'interface a affiché pour un texte, à garder dans l'historique."""

    text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)
    script: Literal["arabic", "latin", "mixed", "unknown"]
    sentiment: Literal["positive", "negative", "uncertain"] | None = None
    sentiment_score: float | None = Field(default=None, ge=0, le=1)
    offensive: Literal["offensive", "non_offensive"] | None = None
    offensive_score: float | None = Field(default=None, ge=0, le=1)


class HistoryCreated(BaseModel):
    """Confirmation d'enregistrement."""

    id: int


class DailyCount(BaseModel):
    """Nombre d'analyses un jour donné."""

    date: str = Field(description="Jour au format AAAA-MM-JJ (UTC).")
    count: int


class RecentAnalysis(BaseModel):
    """Une analyse récente."""

    id: int
    created_at: str
    text: str
    script: str
    sentiment: str | None
    offensive: str | None


class StatsResponse(BaseModel):
    """Statistiques sur les analyses enregistrées."""

    total: int
    sentiment: dict[str, int] = Field(description="positive, negative, uncertain.")
    offensive: dict[str, int] = Field(description="offensive, non_offensive.")
    scripts: dict[str, int] = Field(description="arabic, latin, mixed, unknown.")
    daily: list[DailyCount]
    recent: list[RecentAnalysis]


class Credentials(BaseModel):
    """Email et mot de passe, pour s'inscrire ou se connecter."""

    email: str = Field(
        min_length=5,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
        description="Adresse e-mail.",
        examples=["salma@example.com"],
    )
    password: str = Field(min_length=8, max_length=128, description="Au moins 8 caractères.")

    @field_validator("email", mode="before")
    @classmethod
    def _clean_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class Registration(Credentials):
    """Inscription : e-mail, mot de passe, prénom et nom."""

    first_name: str = Field(min_length=1, max_length=60, description="Prénom.")
    last_name: str = Field(min_length=1, max_length=60, description="Nom.")

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def _clean_name(cls, value: object) -> object:
        return " ".join(value.split()) if isinstance(value, str) else value


class UserOut(BaseModel):
    """Ce que l'API dit d'un compte (jamais le mot de passe)."""

    id: int
    email: str
    first_name: str
    last_name: str
    warned: bool = Field(
        default=False,
        description="Vrai si trop de textes de ce compte sont jugés offensants : avertissement.",
    )
    role: Literal["user", "admin"]
    created_at: str
    avatar: str | None = Field(
        default=None, description="Photo de profil (adresse data:), ou rien."
    )


MAX_AVATAR_LENGTH = 300_000
_AVATAR_PATTERN = r"^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$"


class ProfileUpdate(BaseModel):
    """Modification du profil : seuls les champs envoyés changent."""

    first_name: str | None = Field(default=None, min_length=1, max_length=60)
    last_name: str | None = Field(default=None, min_length=1, max_length=60)
    avatar: str | None = Field(default=None, max_length=MAX_AVATAR_LENGTH, pattern=_AVATAR_PATTERN)

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def _clean_name(cls, value: object) -> object:
        return " ".join(value.split()) if isinstance(value, str) else value


class PasswordChange(BaseModel):
    """Changement de mot de passe : l'ancien est redemandé."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128, description="Au moins 8 caractères.")


class AccountDeletion(BaseModel):
    """Suppression du compte : le mot de passe est redemandé."""

    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """Réponse à une inscription ou une connexion."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserOut


class HistoryItem(BaseModel):
    """Une analyse de l'historique (texte complet)."""

    id: int
    created_at: str
    text: str
    script: str
    sentiment: str | None
    sentiment_score: float | None
    offensive: str | None
    offensive_score: float | None
    hidden: bool = Field(description="Vrai si l'administrateur a bloqué ce commentaire.")


class HistoryPage(BaseModel):
    """Une page de l'historique."""

    total: int
    items: list[HistoryItem]


class AdminUser(BaseModel):
    """Un compte vu par l'administrateur, avec la part de ses textes jugés offensants."""

    id: int
    email: str
    first_name: str
    last_name: str
    role: Literal["user", "admin"]
    is_blocked: bool
    created_at: str
    total: int = Field(description="Nombre de textes analysés.")
    offensive: int = Field(description="Dont textes jugés offensants.")
    offensive_share: float = Field(ge=0, le=1)
    flagged: bool = Field(description="Vrai si la part d'offensants dépasse le seuil d'alerte.")


class AdminOverview(BaseModel):
    """Chiffres globaux pour l'administrateur."""

    users: int
    blocked_users: int
    flagged_users: int
    analyses: int
    offensive_analyses: int
    hidden_analyses: int
    flag_share: float = Field(description="Seuil d'alerte (part d'offensants).")
    flag_min_texts: int = Field(description="Nombre minimal de textes avant d'alerter.")


class AdminUserDetail(BaseModel):
    """Un compte et ses textes."""

    user: AdminUser
    analyses: HistoryPage
