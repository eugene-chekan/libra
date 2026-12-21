"""The events log an admin reads: who did what to the things everyone shares."""

from datetime import timedelta

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, col, delete, select

from app.logging_config import get_logger
from app.models import AuditEvent, EventKind, EventPage, EventRead, User, utcnow

KEPT_FOR = timedelta(days=90)
PAGE_SIZE = 50

log = get_logger(__name__)


def record(
    session: Session, kind: EventKind, actor: User | None, subject: str | None = None
) -> None:
    """Store one event, and delete those past `KEPT_FOR`. Call it once the action is committed.

    Args:
        session: The request's session. The event is written on a session of its own, so a
            failure here cannot undo or fail an action that is already done.
        kind: What happened.
        actor: Who did it, or None when nobody was signed in.
        subject: The account, book or file it happened to. Leave it out when it says what
            somebody reads.
    """
    now = utcnow()
    event = AuditEvent(
        kind=kind, actor=actor.username if actor else None, subject=subject, created_at=now
    )
    try:
        with Session(session.get_bind()) as own:
            own.exec(delete(AuditEvent).where(col(AuditEvent.created_at) < now - KEPT_FOR))
            own.add(event)
            own.commit()
    except SQLAlchemyError:
        log.exception("Could not store the event %s", kind)


def page(session: Session, before: int | None = None) -> EventPage:
    """The newest events, or the newest ones older than `before`.

    Args:
        session: Open database session.
        before: The `next_before` of the page read last.
    """
    query = select(AuditEvent).order_by(col(AuditEvent.id).desc()).limit(PAGE_SIZE + 1)
    if before is not None:
        query = query.where(col(AuditEvent.id) < before)
    rows = session.exec(query).all()
    items = [EventRead.model_validate(row, from_attributes=True) for row in rows[:PAGE_SIZE]]
    return EventPage(items=items, next_before=items[-1].id if len(rows) > PAGE_SIZE else None)
