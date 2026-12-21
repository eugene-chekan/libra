from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlmodel import Session

from app import events, instance_settings
from app.auth import (
    SESSION_COOKIE,
    authenticate,
    clear_session_cookie,
    current_user,
    get_user_by_username,
    issue_session,
    revoke_session,
    set_session_cookie,
)
from app.config import Settings, get_settings
from app.db import get_session
from app.logging_config import get_logger
from app.login_throttle import PasswordAttempt
from app.models import CurrentUserRead, LoginRequest, User, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])

log = get_logger(__name__)


@router.post("/login", response_model=UserRead)
def login(
    credentials: LoginRequest,
    request: Request,
    response: Response,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> User:
    """Exchange credentials for a session cookie."""
    attempt = PasswordAttempt(request, credentials.username)
    user = authenticate(session, credentials.username, credentials.password)
    if user is None:
        attempt.failed()
        known = get_user_by_username(session, credentials.username)
        # Only the name of a real account: what else is typed there may be somebody's password.
        events.record(session, "sign_in_failed", None, known.username if known else None)
        raise HTTPException(status_code=401, detail="Invalid username or password")

    attempt.succeeded()
    raw_token = issue_session(session, user, settings)
    set_session_cookie(response, raw_token, settings)
    log.info("%s signed in", user.username, extra={"event": "sign_in", "user_id": user.id})
    events.record(session, "sign_in", user)
    return user


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
) -> None:
    """Revoke the caller's session, server-side as well as in the browser."""
    raw_token = request.cookies.get(SESSION_COOKIE)
    if raw_token is not None:
        revoke_session(session, raw_token)
    clear_session_cookie(response)
    log.info("%s signed out", user.username, extra={"event": "sign_out", "user_id": user.id})
    events.record(session, "sign_out", user)


@router.get("/me", response_model=CurrentUserRead)
def read_current_user(
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> CurrentUserRead:
    """The caller, plus the one piece of server config they need."""
    account = instance_settings.load(session).mail_account(settings)
    return CurrentUserRead(
        **user.model_dump(include=set(UserRead.model_fields)),
        kindle_sender=account.from_address if account is not None else None,
    )
