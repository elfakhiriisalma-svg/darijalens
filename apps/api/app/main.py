"""Point d'entrée de l'API DarijaLens."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.admin import router as admin_router
from app.analyze import router as analyze_router
from app.auth import get_current_user
from app.auth import router as auth_router
from app.bert_models import preload
from app.config import get_settings
from app.db import check_database, create_first_admin
from app.history import router as history_router
from app.offensive import router as offensive_router
from app.sentiment import router as sentiment_router
from app.translate import router as translate_router

settings = get_settings()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Au démarrage : avertit si la clé secrète est celle par défaut, crée le premier admin."""
    if settings.secret_key == "dev-secret-change-me-only-for-local-use":  # noqa: S105
        logger.warning("SECRET_KEY par défaut : à changer avant tout usage hors de votre PC.")
    try:
        create_first_admin()
    except Exception:  # noqa: BLE001 - la base peut être éteinte : l'API doit quand même démarrer
        logger.warning("Compte administrateur non créé : base de données injoignable.")
    preload()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Analyse et traduction de la darija écrite.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

# Tout le travail sur les textes demande d'être connecté.
logged_in = [Depends(get_current_user)]

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(analyze_router, dependencies=logged_in)
app.include_router(history_router)
app.include_router(offensive_router, dependencies=logged_in)
app.include_router(sentiment_router, dependencies=logged_in)
app.include_router(translate_router, dependencies=logged_in)


@app.get("/health", tags=["monitoring"])
def health() -> dict[str, str]:
    """Indique que le serveur tourne (ne vérifie pas la base)."""
    return {"status": "ok", "version": settings.app_version}


@app.get("/ready", tags=["monitoring"])
def ready() -> JSONResponse:
    """Indique que le serveur ET la base de données sont utilisables."""
    if check_database():
        return JSONResponse({"status": "ready", "database": "ok"})
    return JSONResponse(
        {"status": "not ready", "database": "unreachable"},
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
    )
