"""Inscription, connexion et protection des routes (utilisateur et administrateur)."""

from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import ROLE_ADMIN, ROLE_USER, Analysis, User, get_session
from app.moderation import counts_for_user, is_flagged
from app.schemas import (
    AccountDeletion,
    Credentials,
    PasswordChange,
    ProfileUpdate,
    Registration,
    TokenResponse,
    UserOut,
)
from app.security import create_token, hash_password, read_token, verify_password

router = APIRouter(prefix="/auth", tags=["comptes"])

_bearer = HTTPBearer(auto_error=False, description="Jeton reçu à la connexion.")
_UNAUTHORIZED = {"WWW-Authenticate": "Bearer"}
BLOCKED_MESSAGE = "Ce compte a été bloqué par l'administrateur."
# Hachage d'un mot de passe bidon : on le calcule aussi pour un e-mail inconnu, afin que
# la durée de la réponse ne révèle pas si le compte existe.
_FAKE_HASH = hash_password("mot-de-passe-bidon")


def to_user_out(user: User, session: Session | None = None) -> UserOut:
    """Le compte pour l'API. Avec une session, calcule aussi l'avertissement (hors admin)."""
    created = user.created_at if user.created_at.tzinfo else user.created_at.replace(tzinfo=UTC)
    warned = False
    if session is not None and user.role != ROLE_ADMIN:
        total, offensive = counts_for_user(session, user.id)
        warned = is_flagged(total, offensive)
    return UserOut(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        role=user.role,
        created_at=created.isoformat(),
        warned=warned,
        avatar=user.avatar,
    )


def _token_response(user: User, session: Session) -> TokenResponse:
    return TokenResponse(access_token=create_token(user.id), user=to_user_out(user, session))


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    credentials: Registration,
    session: Session = Depends(get_session),  # noqa: B008
) -> TokenResponse:
    """Crée un compte utilisateur (avec prénom et nom) et le connecte."""
    email = credentials.email.strip().lower()
    if session.scalar(select(User).where(User.email == email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Un compte existe déjà avec cet e-mail.")
    user = User(
        email=email,
        first_name=credentials.first_name,
        last_name=credentials.last_name,
        password_hash=hash_password(credentials.password),
        role=ROLE_USER,
    )
    session.add(user)
    session.commit()
    return _token_response(user, session)


@router.post("/login", response_model=TokenResponse)
def login(
    credentials: Credentials,
    session: Session = Depends(get_session),  # noqa: B008
) -> TokenResponse:
    """Connecte un utilisateur (même message d'erreur si l'e-mail ou le mot de passe est faux)."""
    user = session.scalar(select(User).where(User.email == credentials.email.strip().lower()))
    password_ok = verify_password(credentials.password, user.password_hash if user else _FAKE_HASH)
    if user is None or not password_ok:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "E-mail ou mot de passe incorrect.", _UNAUTHORIZED
        )
    if user.is_blocked:
        raise HTTPException(status.HTTP_403_FORBIDDEN, BLOCKED_MESSAGE)
    return _token_response(user, session)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> User:
    """Le compte connecté. Relu dans la base à chaque requête : un blocage agit tout de suite."""
    user_id = read_token(credentials.credentials) if credentials else None
    user = session.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Connexion requise.", _UNAUTHORIZED)
    if user.is_blocked:
        raise HTTPException(status.HTTP_403_FORBIDDEN, BLOCKED_MESSAGE)
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:  # noqa: B008
    """Réserve une route aux administrateurs."""
    if user.role != ROLE_ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Réservé aux administrateurs.")
    return user


@router.get("/me", response_model=UserOut)
def me(
    user: User = Depends(get_current_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> UserOut:
    """Le compte connecté, avec l'avertissement éventuel."""
    return to_user_out(user, session)


@router.patch("/me", response_model=UserOut)
def update_profile(
    update: ProfileUpdate,
    user: User = Depends(get_current_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> UserOut:
    """Change le prénom, le nom ou la photo. `avatar: null` retire la photo."""
    sent = update.model_fields_set
    if "first_name" in sent and update.first_name is not None:
        user.first_name = update.first_name
    if "last_name" in sent and update.last_name is not None:
        user.last_name = update.last_name
    if "avatar" in sent:
        user.avatar = update.avatar
    session.commit()
    return to_user_out(user, session)


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    change: PasswordChange,
    user: User = Depends(get_current_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> None:
    """Change le mot de passe, après avoir vérifié l'ancien."""
    if not verify_password(change.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Le mot de passe actuel est incorrect.")
    user.password_hash = hash_password(change.new_password)
    session.commit()


@router.post("/delete-account", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    deletion: AccountDeletion,
    user: User = Depends(get_current_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> None:
    """Supprime le compte et tout son historique, après vérification du mot de passe."""
    if user.role == ROLE_ADMIN:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Un compte administrateur ne peut pas être supprimé ici."
        )
    if not verify_password(deletion.password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Le mot de passe est incorrect.")
    session.execute(delete(Analysis).where(Analysis.user_id == user.id))
    session.delete(user)
    session.commit()
