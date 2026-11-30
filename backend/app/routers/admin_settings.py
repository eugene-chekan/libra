from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app import instance_settings
from app.auth import require_admin
from app.db import get_session
from app.logging_config import get_logger
from app.models import SettingsRead, SettingsUpdate, User

router = APIRouter(prefix="/settings", tags=["settings"])

log = get_logger(__name__)


def _read(settings: instance_settings.InstanceSettings) -> SettingsRead:
    return SettingsRead(
        librarian_enabled=settings.librarian_enabled,
        llm_model=settings.llm_model,
        llm_api_key_set=settings.llm_api_key is not None,
    )


@router.get("", response_model=SettingsRead)
def get_settings(
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
) -> SettingsRead:
    """The instance settings; the API key shows only whether it is set."""
    return _read(instance_settings.load(session))


@router.patch("", response_model=SettingsRead)
def update_settings(
    changes: SettingsUpdate,
    session: Session = Depends(get_session),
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
    return _read(settings)
