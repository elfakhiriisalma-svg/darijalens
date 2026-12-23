"""Règle d'alerte : à partir de quelle part de textes offensants un compte est signalé."""

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import Analysis


def is_flagged(total: int, offensive: int) -> bool:
    """Vrai si le compte a assez de textes et une part d'offensants au-dessus du seuil."""
    settings = get_settings()
    return total >= settings.flag_min_texts and offensive / total >= settings.flag_offensive_share


def counts_for_user(session: Session, user_id: int) -> tuple[int, int]:
    """(nombre de textes, dont offensants) d'un compte."""
    offensive = func.sum(case((Analysis.offensive == "offensive", 1), else_=0))
    total, off = session.execute(
        select(func.count(), offensive).where(Analysis.user_id == user_id)
    ).one()
    return int(total), int(off or 0)
