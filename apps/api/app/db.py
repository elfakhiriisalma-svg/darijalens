"""Accès à la base de données (PostgreSQL en production, SQLite possible en local)."""

import logging
from collections.abc import Iterator
from datetime import UTC, datetime
from functools import lru_cache

from fastapi import HTTPException, status
from sqlalchemy import (
    Boolean,
    DateTime,
    Engine,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    inspect,
    select,
    text,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.config import get_settings
from app.security import hash_password

MAX_STORED_TEXT = 5000
ROLE_USER, ROLE_ADMIN = "user", "admin"

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Classe de base des tables."""


class User(Base):
    """Un compte : utilisateur ou administrateur."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(60), default="")
    last_name: Mapped[str] = mapped_column(String(60), default="")
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16), default=ROLE_USER)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    # Photo de profil, réduite par le navigateur et stockée sous forme d'adresse « data: ».
    avatar: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class Analysis(Base):
    """Une analyse faite par un utilisateur, avec le texte complet."""

    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    # Passe à True quand l'administrateur bloque ce commentaire.
    hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    text: Mapped[str] = mapped_column(String(MAX_STORED_TEXT))
    script: Mapped[str] = mapped_column(String(16))
    sentiment: Mapped[str | None] = mapped_column(String(16), nullable=True)
    sentiment_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    offensive: Mapped[str | None] = mapped_column(String(16), nullable=True)
    offensive_score: Mapped[float | None] = mapped_column(Float, nullable=True)


@lru_cache
def get_engine() -> Engine:
    """Crée le moteur de connexion. pool_pre_ping évite d'utiliser une connexion morte."""
    url = get_settings().database_url
    options = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {}
    return create_engine(url, pool_pre_ping=True, **options)


def check_database(engine: Engine | None = None) -> bool:
    """Retourne True si la base répond à une requête simple, False sinon."""
    try:
        with (engine or get_engine()).connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:  # noqa: BLE001 - toute panne de connexion signifie "pas prête"
        return False


_tables_ready: set[str] = set()


def ensure_tables(engine: Engine) -> None:
    """Crée les tables si elles n'existent pas (une seule fois par base)."""
    key = str(engine.url)
    if key not in _tables_ready:
        Base.metadata.create_all(engine)
        _add_missing_columns(engine)
        _tables_ready.add(key)


def _add_missing_columns(engine: Engine) -> None:
    """Ajoute à une ancienne base les colonnes apparues depuis sa création (sans la vider)."""
    existing = {column["name"] for column in inspect(engine).get_columns("users")}
    if "avatar" not in existing:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE users ADD COLUMN avatar TEXT"))


def create_first_admin() -> None:
    """Crée le compte administrateur décrit par ADMIN_EMAIL et ADMIN_PASSWORD, s'il manque."""
    settings = get_settings()
    email = settings.admin_email.strip().lower()
    if not email or not settings.admin_password:
        return
    engine = get_engine()
    ensure_tables(engine)
    with Session(engine) as session:
        if session.scalar(select(User).where(User.email == email)) is None:
            session.add(
                User(
                    email=email,
                    first_name=settings.admin_first_name.strip(),
                    last_name=settings.admin_last_name.strip(),
                    password_hash=hash_password(settings.admin_password),
                    role=ROLE_ADMIN,
                )
            )
            session.commit()
            logger.info("Compte administrateur créé : %s", email)


def get_session() -> Iterator[Session]:
    """Ouvre une session. Répond 503 avec une explication si la base est injoignable."""
    try:
        engine = get_engine()
        ensure_tables(engine)
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Base de données injoignable. Lancez `docker compose up -d db`, "
                "ou utilisez SQLite en local avec DATABASE_URL=sqlite:///darijalens.db."
            ),
        ) from error
    with Session(engine) as session:
        yield session
