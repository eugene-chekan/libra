from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select

from app import events, library
from app.auth import (
    SESSION_COOKIE,
    current_user,
    end_other_sessions,
    get_user_by_username,
    hash_password,
    normalise_username,
    require_admin,
    verify_password,
)
from app.db import get_session
from app.logging_config import get_logger
from app.login_throttle import PasswordAttempt
from app.models import ReadingNumbers, User, UserCreate, UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])

log = get_logger(__name__)

CURRENT_PASSWORD_MISSING = "Enter your current password."
CURRENT_PASSWORD_WRONG = "The current password is wrong."


@router.get("", response_model=list[UserRead])
def list_users(
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
) -> list[User]:
    return list(session.exec(select(User)).all())


@router.post("", response_model=UserRead, status_code=201)
def create_user(
    new_user: UserCreate,
    session: Session = Depends(get_session),
    admin: User = Depends(require_admin),
) -> User:
    """Create an account."""
    username = normalise_username(new_user.username)
    if not username:
        raise HTTPException(status_code=422, detail="Username must not be empty")
    if not new_user.password:
        raise HTTPException(status_code=422, detail="Password must not be empty")
    if get_user_by_username(session, username) is not None:
        raise HTTPException(status_code=409, detail="Username already taken")

    user = User(
        username=username,
        password_hash=hash_password(new_user.password),
        is_admin=new_user.is_admin,
        kindle_email=new_user.kindle_email,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    log.info(
        "%s created the account %s",
        admin.username,
        user.username,
        extra={"event": "user_created", "user_id": user.id, "by_user_id": admin.id},
    )
    events.record(session, "user_created", admin, user.username)
    return user


def _require_current_password(request: Request, user: User, given: str | None) -> None:
    """Refuse a new password for your own account without the current one."""
    if not given:
        raise HTTPException(status_code=422, detail=CURRENT_PASSWORD_MISSING)
    attempt = PasswordAttempt(request, user.username)
    if not verify_password(user.password_hash, given):
        attempt.failed()
        # Not a 401: the client reads that as an ended session.
        raise HTTPException(status_code=422, detail=CURRENT_PASSWORD_WRONG)
    attempt.succeeded()


@router.get("/me/reading", response_model=ReadingNumbers)
def read_reading_numbers(
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
) -> ReadingNumbers:
    """How much the caller has read and written."""
    return library.reading_numbers(session, user)


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    update: UserUpdate,
    request: Request,
    session: Session = Depends(get_session),
    caller: User = Depends(current_user),
) -> User:
    """Update a profile."""
    if user_id != caller.id and not caller.is_admin:
        raise HTTPException(status_code=403, detail="Cannot modify another user")

    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    fields = update.model_dump(exclude_unset=True)
    current_password = fields.pop("current_password", None)
    changed = sorted(fields)

    if "is_admin" in fields and not caller.is_admin:
        raise HTTPException(status_code=403, detail="Only an admin can change admin status")

    if user.id == caller.id and fields.get("is_admin") is False:
        raise HTTPException(status_code=409, detail="Cannot remove your own admin status")

    if "password" in fields:
        password = fields.pop("password")
        if not password:
            raise HTTPException(status_code=422, detail="Password must not be empty")
        if user.id == caller.id:
            _require_current_password(request, user, current_password)
        user.password_hash = hash_password(password)
        # Whoever knew the old password is signed out with it.
        own_session = request.cookies.get(SESSION_COOKIE) if user.id == caller.id else None
        end_other_sessions(session, user, keep=own_session)

    profile_changed = any(getattr(user, key) != value for key, value in fields.items())
    for key, value in fields.items():
        setattr(user, key, value)

    session.add(user)
    session.commit()
    session.refresh(user)
    log.info(
        "%s changed the account %s",
        caller.username,
        user.username,
        extra={
            "event": "user_updated",
            "user_id": user.id,
            "by_user_id": caller.id,
            # The names of the fields, never their values: one of them can be a password.
            "fields": changed,
        },
    )
    if "password" in update.model_fields_set:
        events.record(session, "password_changed", caller, user.username)
    if profile_changed:
        events.record(session, "user_updated", caller, user.username)
    return user


@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: int,
    session: Session = Depends(get_session),
    caller: User = Depends(require_admin),
) -> None:
    """Remove an account and everything private to it."""
    user = session.get(User, user_id)
    username = user.username if user else None
    try:
        library.delete_user(session, user_id, caller)
    except library.UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    except library.SelfDeletionError as exc:
        raise HTTPException(status_code=409, detail="Cannot delete your own account") from exc
    log.info(
        "%s deleted the account %s",
        caller.username,
        user_id,
        extra={"event": "user_deleted", "user_id": user_id, "by_user_id": caller.id},
    )
    events.record(session, "user_deleted", caller, username)
