"""Espace administrateur : surveiller les comptes, bloquer un texte ou un utilisateur."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.auth import require_admin, to_user_out
from app.config import get_settings
from app.db import ROLE_ADMIN, Analysis, User, get_session
from app.history import page_of_history, to_history_item
from app.moderation import counts_for_user, is_flagged
from app.schemas import AdminOverview, AdminUser, AdminUserDetail, HistoryItem

router = APIRouter(prefix="/admin", tags=["administration"], dependencies=[Depends(require_admin)])


def _admin_user(user: User, total: int, offensive: int) -> AdminUser:
    return AdminUser(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        role=user.role,
        is_blocked=user.is_blocked,
        created_at=to_user_out(user).created_at,
        total=total,
        offensive=offensive,
        offensive_share=(offensive / total) if total else 0.0,
        flagged=is_flagged(total, offensive) if total else False,
    )


def _counts_by_user(session: Session) -> dict[int, tuple[int, int]]:
    """Pour chaque compte : (nombre de textes, dont offensants)."""
    offensive = func.sum(case((Analysis.offensive == "offensive", 1), else_=0))
    rows = session.execute(
        select(Analysis.user_id, func.count(), offensive).group_by(Analysis.user_id)
    ).all()
    return {user_id: (int(total), int(off or 0)) for user_id, total, off in rows}


def _get_user(session: Session, user_id: int) -> User:
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Compte introuvable.")
    return user


@router.get("/overview", response_model=AdminOverview)
def overview(session: Session = Depends(get_session)) -> AdminOverview:  # noqa: B008
    """Chiffres globaux : comptes, textes, comptes à surveiller."""
    settings = get_settings()
    counts = _counts_by_user(session)
    users = session.scalars(select(User)).all()
    return AdminOverview(
        users=len(users),
        blocked_users=sum(user.is_blocked for user in users),
        flagged_users=sum(is_flagged(*counts.get(user.id, (0, 0))) for user in users),
        analyses=sum(total for total, _ in counts.values()),
        offensive_analyses=sum(offensive for _, offensive in counts.values()),
        hidden_analyses=session.scalar(
            select(func.count()).select_from(Analysis).where(Analysis.hidden.is_(True))
        )
        or 0,
        flag_share=settings.flag_offensive_share,
        flag_min_texts=settings.flag_min_texts,
    )


@router.get("/users", response_model=list[AdminUser])
def list_users(session: Session = Depends(get_session)) -> list[AdminUser]:  # noqa: B008
    """Tous les comptes ; ceux à surveiller (part d'offensants élevée) d'abord."""
    counts = _counts_by_user(session)
    users = [
        _admin_user(user, *counts.get(user.id, (0, 0)))
        for user in session.scalars(select(User).order_by(User.id)).all()
    ]
    users.sort(key=lambda u: (not u.flagged, -u.offensive_share, u.id))
    return users


@router.get("/users/{user_id}", response_model=AdminUserDetail)
def user_detail(
    user_id: int,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),  # noqa: B008
) -> AdminUserDetail:
    """Un compte et ses textes (les offensants se repèrent dans la liste)."""
    user = _get_user(session, user_id)
    total, offensive = _counts_by_user(session).get(user.id, (0, 0))
    return AdminUserDetail(
        user=_admin_user(user, total, offensive),
        analyses=page_of_history(session, user.id, limit, offset),
    )


def _set_blocked(session: Session, user_id: int, blocked: bool) -> AdminUser:
    user = _get_user(session, user_id)
    if user.role == ROLE_ADMIN:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Un administrateur ne peut pas être bloqué."
        )
    if blocked and not user.is_blocked and not is_flagged(*counts_for_user(session, user.id)):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Ce compte n'a pas atteint le seuil d'alerte : il ne peut pas être bloqué.",
        )
    user.is_blocked = blocked
    session.commit()
    total, offensive = _counts_by_user(session).get(user.id, (0, 0))
    return _admin_user(user, total, offensive)


@router.post("/users/{user_id}/block", response_model=AdminUser)
def block_user(user_id: int, session: Session = Depends(get_session)) -> AdminUser:  # noqa: B008
    """Bloque un compte : il ne peut plus se connecter, et sa session s'arrête tout de suite."""
    return _set_blocked(session, user_id, True)


@router.post("/users/{user_id}/unblock", response_model=AdminUser)
def unblock_user(user_id: int, session: Session = Depends(get_session)) -> AdminUser:  # noqa: B008
    """Rend l'accès à un compte bloqué."""
    return _set_blocked(session, user_id, False)


def _set_hidden(session: Session, analysis_id: int, hidden: bool) -> HistoryItem:
    row = session.get(Analysis, analysis_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analyse introuvable.")
    row.hidden = hidden
    session.commit()
    return to_history_item(row)


@router.post("/analyses/{analysis_id}/hide", response_model=HistoryItem)
def hide_analysis(analysis_id: int, session: Session = Depends(get_session)) -> HistoryItem:  # noqa: B008
    """Bloque un commentaire (il est marqué comme masqué, pas supprimé)."""
    return _set_hidden(session, analysis_id, True)


@router.post("/analyses/{analysis_id}/unhide", response_model=HistoryItem)
def unhide_analysis(analysis_id: int, session: Session = Depends(get_session)) -> HistoryItem:  # noqa: B008
    """Débloque un commentaire."""
    return _set_hidden(session, analysis_id, False)


@router.delete("/analyses/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis(analysis_id: int, session: Session = Depends(get_session)) -> Response:  # noqa: B008
    """Supprime définitivement un commentaire."""
    row = session.get(Analysis, analysis_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analyse introuvable.")
    session.delete(row)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
