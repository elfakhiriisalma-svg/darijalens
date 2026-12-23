"""Historique personnel des analyses et statistiques du tableau de bord."""

from collections import Counter
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import MAX_STORED_TEXT, Analysis, User, get_session
from app.schemas import (
    DailyCount,
    HistoryCreated,
    HistoryEntry,
    HistoryItem,
    HistoryPage,
    RecentAnalysis,
    StatsResponse,
)

router = APIRouter(tags=["historique"])

SENTIMENT_KEYS = ("positive", "negative", "uncertain")
OFFENSIVE_KEYS = ("offensive", "non_offensive")
SCRIPT_KEYS = ("arabic", "latin", "mixed", "unknown")
RECENT_LIMIT = 10


def _as_utc(moment: datetime) -> datetime:
    """SQLite rend des dates sans fuseau : on les considère comme UTC."""
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _counts(session: Session, user: User, column, keys: tuple[str, ...]) -> dict[str, int]:
    query = select(column, func.count()).where(Analysis.user_id == user.id).group_by(column)
    found = dict(session.execute(query).all())
    return {key: int(found.get(key, 0)) for key in keys}


@router.post("/history", response_model=HistoryCreated, status_code=status.HTTP_201_CREATED)
def add_to_history(
    entry: HistoryEntry,
    session: Session = Depends(get_session),  # noqa: B008
    user: User = Depends(get_current_user),  # noqa: B008
) -> HistoryCreated:
    """Enregistre une analyse dans l'historique de l'utilisateur connecté."""
    row = Analysis(
        user_id=user.id,
        text=entry.text.strip()[:MAX_STORED_TEXT],
        script=entry.script,
        sentiment=entry.sentiment,
        sentiment_score=entry.sentiment_score,
        offensive=entry.offensive,
        offensive_score=entry.offensive_score,
    )
    session.add(row)
    session.commit()
    return HistoryCreated(id=row.id)


def to_history_item(row: Analysis) -> HistoryItem:
    return HistoryItem(
        id=row.id,
        created_at=_as_utc(row.created_at).isoformat(),
        text=row.text,
        script=row.script,
        sentiment=row.sentiment,
        sentiment_score=row.sentiment_score,
        offensive=row.offensive,
        offensive_score=row.offensive_score,
        hidden=row.hidden,
    )


def page_of_history(
    session: Session, user_id: int, limit: int, offset: int, search: str = ""
) -> HistoryPage:
    """Une page des analyses d'un utilisateur, la plus récente d'abord."""
    conditions = [Analysis.user_id == user_id]
    if search.strip():
        conditions.append(Analysis.text.ilike(f"%{search.strip()}%"))
    total = session.scalar(select(func.count()).select_from(Analysis).where(*conditions)) or 0
    rows = session.scalars(
        select(Analysis)
        .where(*conditions)
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return HistoryPage(total=total, items=[to_history_item(row) for row in rows])


@router.get("/history", response_model=HistoryPage)
def list_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    q: str = Query(default="", max_length=100, description="Mot à chercher dans les textes."),
    session: Session = Depends(get_session),  # noqa: B008
    user: User = Depends(get_current_user),  # noqa: B008
) -> HistoryPage:
    """Tous vos textes analysés, du plus récent au plus ancien."""
    return page_of_history(session, user.id, limit, offset, q)


@router.delete("/history/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_one(
    analysis_id: int,
    session: Session = Depends(get_session),  # noqa: B008
    user: User = Depends(get_current_user),  # noqa: B008
) -> Response:
    """Supprime une de vos analyses (jamais celle d'un autre)."""
    row = session.get(Analysis, analysis_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analyse introuvable.")
    session.delete(row)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/history", status_code=status.HTTP_204_NO_CONTENT)
def clear_history(
    session: Session = Depends(get_session),  # noqa: B008
    user: User = Depends(get_current_user),  # noqa: B008
) -> Response:
    """Efface l'historique de l'utilisateur connecté (pas celui des autres)."""
    session.execute(delete(Analysis).where(Analysis.user_id == user.id))
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/stats", response_model=StatsResponse)
def stats(
    days: int = Query(default=14, ge=1, le=90, description="Nombre de jours pour la courbe."),
    session: Session = Depends(get_session),  # noqa: B008
    user: User = Depends(get_current_user),  # noqa: B008
) -> StatsResponse:
    """Statistiques de l'utilisateur connecté : totaux, activité par jour, analyses récentes."""
    today = datetime.now(UTC).date()
    first_day = today - timedelta(days=days - 1)
    window_start = datetime.combine(first_day, datetime.min.time(), tzinfo=UTC)

    moments = session.scalars(
        select(Analysis.created_at).where(
            Analysis.user_id == user.id, Analysis.created_at >= window_start
        )
    )
    per_day = Counter(_as_utc(moment).date() for moment in moments)
    daily = [
        DailyCount(date=(day := first_day + timedelta(days=offset)).isoformat(), count=per_day[day])
        for offset in range(days)
    ]

    recent_rows = session.scalars(
        select(Analysis)
        .where(Analysis.user_id == user.id)
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .limit(RECENT_LIMIT)
    ).all()
    return StatsResponse(
        total=session.scalar(
            select(func.count()).select_from(Analysis).where(Analysis.user_id == user.id)
        )
        or 0,
        sentiment=_counts(session, user, Analysis.sentiment, SENTIMENT_KEYS),
        offensive=_counts(session, user, Analysis.offensive, OFFENSIVE_KEYS),
        scripts=_counts(session, user, Analysis.script, SCRIPT_KEYS),
        daily=daily,
        recent=[
            RecentAnalysis(
                id=row.id,
                created_at=_as_utc(row.created_at).isoformat(),
                text=row.text,
                script=row.script,
                sentiment=row.sentiment,
                offensive=row.offensive,
            )
            for row in recent_rows
        ],
    )
