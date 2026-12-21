from fastapi import APIRouter, Depends
from sqlmodel import Session

from app import events
from app.auth import require_admin
from app.db import get_session
from app.models import EventPage, User

router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=EventPage)
def list_events(
    before: int | None = None,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
) -> EventPage:
    """What happened on this installation, newest first, a page at a time."""
    return events.page(session, before)
