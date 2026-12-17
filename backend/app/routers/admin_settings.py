from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app import instance_settings, mailer
from app.auth import require_admin
from app.config import Settings, get_settings
from app.db import get_session
from app.logging_config import get_logger
from app.mailer import SendFailedError, get_mailer
from app.models import (
    EmailTestCreate,
    EmailTestRead,
    SettingsRead,
    SettingsUpdate,
    User,
    utcnow,
)

router = APIRouter(prefix="/settings", tags=["settings"])

log = get_logger(__name__)


def _read(settings: instance_settings.InstanceSettings, env: Settings) -> SettingsRead:
    """The settings, with the SMTP fields of the account in use, or the stored ones if none is."""
    shown = dict(
        librarian_enabled=settings.librarian_enabled,
        llm_model=settings.llm_model,
        llm_api_key_set=settings.llm_api_key is not None,
    )
    account = settings.smtp_account(env)
    if account is None:
        return SettingsRead(
            **shown,
            smtp_host=settings.smtp_host,
            smtp_port=settings.smtp_port,
            smtp_username=settings.smtp_username,
            smtp_password_set=settings.smtp_password is not None,
            smtp_from=settings.smtp_from,
            smtp_starttls=settings.smtp_starttls,
            smtp_in_use=None,
        )
    return SettingsRead(
        **shown,
        smtp_host=account.host,
        smtp_port=account.port,
        smtp_username=account.username,
        smtp_password_set=bool(account.password),
        smtp_from=account.from_address,
        smtp_starttls=account.starttls,
        smtp_in_use=account.source,
    )


@router.get("", response_model=SettingsRead)
def get_instance_settings(
    session: Session = Depends(get_session),
    env: Settings = Depends(get_settings),
    _: User = Depends(require_admin),
) -> SettingsRead:
    """The instance settings; a secret shows only whether it is set."""
    return _read(instance_settings.load(session), env)


@router.patch("", response_model=SettingsRead)
def update_settings(
    changes: SettingsUpdate,
    session: Session = Depends(get_session),
    env: Settings = Depends(get_settings),
    admin: User = Depends(require_admin),
) -> SettingsRead:
    """Change the settings sent; the others stay as they are."""
    values = changes.model_dump(exclude_unset=True)
    try:
        settings = instance_settings.update(session, values)
    except instance_settings.SettingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    log.info(
        "%s changed the settings %s",
        admin.username,
        ", ".join(sorted(values)),
        extra={"event": "settings_changed", "keys": sorted(values), "by_user_id": admin.id},
    )
    return _read(settings, env)


@router.post("/test-email", status_code=202, response_model=EmailTestRead)
def send_test_email(
    test: EmailTestCreate,
    session: Session = Depends(get_session),
    env: Settings = Depends(get_settings),
    admin: User = Depends(require_admin),
    send=Depends(get_mailer),
) -> EmailTestRead:
    """Send a short email with the saved mail account, so an admin can check it."""
    account = instance_settings.load(session).smtp_account(env)
    if account is None:
        raise HTTPException(status_code=503, detail="No mail account is set on this server")
    message = mailer.build_test_message(to_address=test.to, from_address=account.from_address)
    try:
        send(message, account)
    except SendFailedError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    log.info(
        "%s sent a test email with the %s mail account",
        admin.username,
        account.source,
        extra={"event": "test_email_sent", "source": account.source, "by_user_id": admin.id},
    )
    return EmailTestRead(sent_to=test.to, attempted_at=utcnow())
