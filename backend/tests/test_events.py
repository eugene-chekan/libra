"""The events log: what it records, what it must not, and how long it keeps it."""

from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.events import KEPT_FOR, PAGE_SIZE, record
from app.models import AuditEvent, User, utcnow
from tests.conftest import USER_PASSWORD
from tests.epub_factory import build_epub

TITLE = "A Very Private Title"


def _events(session: Session) -> list[tuple[str, str | None, str | None]]:
    """Every stored event as (kind, actor, subject), oldest first."""
    rows = session.exec(select(AuditEvent).order_by(AuditEvent.id)).all()
    return [(row.kind, row.actor, row.subject) for row in rows]


def _upload(client: TestClient, folder: Path) -> int:
    epub = build_epub(folder / "a.epub", titles=[TITLE])
    response = client.post("/books/upload", files={"file": ("a.epub", epub.read_bytes())})
    assert response.status_code == 201
    return response.json()["id"]


def test_signing_in_and_out_are_recorded(
    anon_client: TestClient, session: Session, user: User
) -> None:
    anon_client.post("/auth/login", json={"username": "reader", "password": USER_PASSWORD})
    anon_client.post("/auth/logout")

    assert _events(session) == [("sign_in", "reader", None), ("sign_out", "reader", None)]


def test_a_failed_sign_in_names_the_account(
    anon_client: TestClient, session: Session, user: User
) -> None:
    anon_client.post("/auth/login", json={"username": "Reader", "password": "wrong"})

    assert _events(session) == [("sign_in_failed", None, "reader")]


def test_an_unknown_username_is_never_stored(anon_client: TestClient, session: Session) -> None:
    """People type their password into the wrong box."""
    anon_client.post("/auth/login", json={"username": "my-secret-password", "password": ""})

    assert _events(session) == [("sign_in_failed", None, None)]


def test_what_happens_to_a_book_is_recorded_by_title(
    admin_client: TestClient, session: Session, tmp_path: Path
) -> None:
    book_id = _upload(admin_client, tmp_path)
    admin_client.patch(f"/books/{book_id}", json={"title": "Renamed"})
    admin_client.delete(f"/books/{book_id}/cover")
    admin_client.delete(f"/books/{book_id}")

    assert _events(session) == [
        ("book_uploaded", "keeper", TITLE),
        ("book_updated", "keeper", "Renamed"),
        ("book_updated", "keeper", "Renamed"),
        ("book_deleted", "keeper", "Renamed"),
    ]


def test_a_kindle_send_does_not_name_the_book(
    kindle_client: TestClient, session: Session, user: User, tmp_path: Path
) -> None:
    user.kindle_email = "me@kindle.com"
    session.add(user)
    session.commit()
    book_id = _upload(kindle_client, tmp_path)

    assert kindle_client.post(f"/books/{book_id}/send-to-kindle").status_code == 202

    assert _events(session)[-1] == ("book_sent_to_kindle", "reader", None)


def test_what_happens_to_an_account_is_recorded(admin_client: TestClient, session: Session) -> None:
    created = admin_client.post("/users", json={"username": "newbie", "password": "pw"}).json()
    account = f"/users/{created['id']}"
    admin_client.patch(account, json={"is_admin": True})
    admin_client.patch(account, json={"password": "another-secret"})
    admin_client.delete(account)

    assert _events(session) == [
        ("user_created", "keeper", "newbie"),
        ("user_updated", "keeper", "newbie"),
        ("password_changed", "keeper", "newbie"),
        ("user_deleted", "keeper", "newbie"),
    ]


def test_saving_an_account_unchanged_is_not_an_event(
    admin_client: TestClient, session: Session, user: User
) -> None:
    """The admin form sends every field each time."""
    admin_client.patch(f"/users/{user.id}", json={"kindle_email": None, "is_admin": False})

    assert _events(session) == []


def test_settings_and_maintenance_are_recorded(admin_client: TestClient, session: Session) -> None:
    admin_client.patch("/settings", json={"smtp_password": "smtp-secret"})
    admin_client.post("/maintenance/prune-sessions")
    admin_client.post("/maintenance/vacuum")

    assert _events(session) == [
        ("settings_changed", "keeper", None),
        ("sessions_pruned", "keeper", None),
        ("database_vacuumed", "keeper", None),
    ]


def test_what_a_reader_does_with_a_book_is_not_recorded(
    client: TestClient, session: Session, tmp_path: Path
) -> None:
    book_id = _upload(client, tmp_path)
    before = _events(session)

    responses = [
        client.put(f"/books/{book_id}/state", json={"rating": 5, "progress": 0.5}),
        client.post(f"/books/{book_id}/notes", json={"text": "a thought"}),
        client.post("/shelves", json={"name": "Secret"}),
        client.post("/tags", json={"name": "mine"}),
        client.get(f"/books/{book_id}/file"),
    ]

    assert [r.status_code for r in responses if not r.is_success] == []
    assert _events(session) == before


def test_an_event_is_kept_for_its_time_and_no_longer(session: Session, user: User) -> None:
    now = utcnow()
    for name, age in (("old", KEPT_FOR + timedelta(minutes=1)), ("recent", timedelta(days=1))):
        session.add(AuditEvent(kind="sign_in", actor=name, created_at=now - age))
    session.commit()

    record(session, "sign_in", user)

    assert [actor for _, actor, _ in _events(session)] == ["recent", "reader"]


def test_a_failed_write_does_not_fail_what_already_happened(
    anon_client: TestClient, session: Session, user: User
) -> None:
    AuditEvent.__table__.drop(session.connection())
    session.commit()

    response = anon_client.post(
        "/auth/login", json={"username": "reader", "password": USER_PASSWORD}
    )

    assert response.status_code == 200


def test_only_an_admin_reads_the_log(client: TestClient) -> None:
    assert client.get("/events").status_code == 403


def test_the_log_is_newest_first_and_comes_in_pages(
    admin_client: TestClient, session: Session
) -> None:
    total = PAGE_SIZE + 2
    session.add_all(AuditEvent(kind="sign_in", actor=f"u{i}") for i in range(total))
    session.commit()

    first = admin_client.get("/events").json()
    second = admin_client.get("/events", params={"before": first["next_before"]}).json()

    assert [item["actor"] for item in first["items"] + second["items"]] == [
        f"u{i}" for i in reversed(range(total))
    ]
    assert len(first["items"]) == PAGE_SIZE
    assert second["next_before"] is None


@pytest.mark.parametrize("count", [0, PAGE_SIZE])
def test_a_page_that_is_the_last_one_says_so(
    admin_client: TestClient, session: Session, count: int
) -> None:
    session.add_all(AuditEvent(kind="sign_in", actor="reader") for _ in range(count))
    session.commit()

    page = admin_client.get("/events").json()

    assert len(page["items"]) == count
    assert page["next_before"] is None
