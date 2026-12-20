"""Sending through Resend's HTTPS API, and choosing it in the settings.

See docs/specs/resend-email.md.
"""

import base64
import json
import logging
from collections.abc import Generator
from pathlib import Path

import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings
from app.instance_settings import (
    EMAIL_PROVIDER,
    RESEND_API_KEY,
    RESEND_FROM,
    SMTP_HOST,
    SettingError,
    load,
    update,
)
from app.mailer import (
    RESEND_URL,
    ResendAccount,
    SendFailedError,
    SmtpAccount,
    build_message,
    build_test_message,
    get_mailer,
    resend_payload,
    send_message,
)
from app.models import User
from tests.conftest import _build_client
from tests.epub_factory import epub_bytes

API_KEY = "re_test_key_do_not_leak"

RESEND_SETUP = {
    EMAIL_PROVIDER: "resend",
    RESEND_API_KEY: API_KEY,
    RESEND_FROM: "libra@mylibra.test",
}

ACCOUNT = ResendAccount(api_key=API_KEY, from_address="libra@mylibra.test", timeout_seconds=5)


def _book_message():
    return build_message(
        to_address="reader@kindle.com",
        from_address="libra@mylibra.test",
        title="Dune",
        author="Frank Herbert",
        content=b"epub bytes",
        filename="dune.epub",
    )


def _answering(status: int, body: str = "{}", seen: list | None = None) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, text=body)

    return httpx.MockTransport(handle)


# --- the request -----------------------------------------------------------


def test_the_payload_has_the_text_and_the_book_in_base64() -> None:
    payload = resend_payload(_book_message())

    assert payload["from"] == "libra@mylibra.test"
    assert payload["to"] == ["reader@kindle.com"]
    assert payload["subject"] == "Dune"
    assert payload["text"].startswith("Dune by Frank Herbert")
    assert payload["attachments"] == [
        {"filename": "dune.epub", "content": base64.b64encode(b"epub bytes").decode("ascii")}
    ]


def test_a_test_email_has_no_attachments() -> None:
    message = build_test_message(to_address="a@example.test", from_address="libra@mylibra.test")

    assert "attachments" not in resend_payload(message)


def test_the_email_is_posted_to_resend_with_the_key() -> None:
    seen: list[httpx.Request] = []
    message = _book_message()

    send_message(message, ACCOUNT, transport=_answering(200, '{"id": "1"}', seen))

    (request,) = seen
    assert str(request.url) == RESEND_URL
    assert request.headers["Authorization"] == f"Bearer {API_KEY}"
    assert json.loads(request.content) == resend_payload(message)


# --- errors ----------------------------------------------------------------


@pytest.mark.parametrize("status", [401, 403])
def test_a_refused_key_or_sender_says_so(status: int) -> None:
    with pytest.raises(SendFailedError, match="Resend refused the API key or the sender address"):
        send_message(_book_message(), ACCOUNT, transport=_answering(status))


def test_a_server_error_page_is_unreachable() -> None:
    transport = _answering(502, "<html>Bad gateway</html>")

    with pytest.raises(SendFailedError, match="Resend could not be reached"):
        send_message(_book_message(), ACCOUNT, transport=transport)


def test_no_connection_is_unreachable() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route", request=request)

    with pytest.raises(SendFailedError, match="Resend could not be reached"):
        send_message(_book_message(), ACCOUNT, transport=httpx.MockTransport(refuse))


def test_the_log_never_has_the_key(caplog: pytest.LogCaptureFixture) -> None:
    echo = json.dumps({"message": f"API key {API_KEY} is invalid"})

    with caplog.at_level(logging.DEBUG), pytest.raises(SendFailedError):
        send_message(_book_message(), ACCOUNT, transport=_answering(403, echo))

    assert caplog.records
    assert all(API_KEY not in record.getMessage() for record in caplog.records)


# --- the settings ----------------------------------------------------------


def test_resend_chosen_gives_a_resend_account(session: Session, smtp_settings: Settings) -> None:
    update(session, RESEND_SETUP)

    account = load(session).mail_account(smtp_settings)

    assert account == ResendAccount(
        api_key=API_KEY,
        from_address="libra@mylibra.test",
        timeout_seconds=smtp_settings.smtp_timeout_seconds,
    )
    assert API_KEY not in repr(account)


def test_resend_without_a_key_has_no_account(session: Session, smtp_settings: Settings) -> None:
    update(session, {**RESEND_SETUP, RESEND_API_KEY: None})

    assert load(session).mail_account(smtp_settings) is None


def test_switching_back_keeps_both_accounts(session: Session, smtp_settings: Settings) -> None:
    update(session, {**RESEND_SETUP, SMTP_HOST: "mail.stored.test"})
    update(session, {EMAIL_PROVIDER: "smtp"})

    settings = load(session)
    account = settings.mail_account(smtp_settings)
    assert isinstance(account, SmtpAccount)
    assert account.host == "mail.stored.test"
    assert settings.resend_api_key is not None


def test_another_provider_is_refused_and_stores_nothing(session: Session) -> None:
    with pytest.raises(SettingError, match=EMAIL_PROVIDER):
        update(session, {**RESEND_SETUP, EMAIL_PROVIDER: "sendgrid"})

    assert load(session).resend_from is None


def test_the_sender_must_be_an_address(session: Session) -> None:
    with pytest.raises(SettingError, match=RESEND_FROM):
        update(session, {RESEND_FROM: "not an address"})


def test_a_refused_key_is_named_but_never_shown(session: Session) -> None:
    with pytest.raises(SettingError) as raised:
        update(session, {RESEND_API_KEY: 42, EMAIL_PROVIDER: "x"})

    assert RESEND_API_KEY in str(raised.value)
    assert "42" not in str(raised.value)


def test_the_environment_can_choose_resend(session: Session, library_dir: Path) -> None:
    env = Settings(
        database_url="sqlite://",
        library_dir=library_dir,
        email_provider="resend",
        resend_api_key=API_KEY,
        resend_from="libra@mylibra.test",
    )

    settings = load(session)

    assert isinstance(settings.mail_account(env), ResendAccount)
    sources = settings.mail_sources(env)
    assert [sources[key] for key in (EMAIL_PROVIDER, RESEND_API_KEY, RESEND_FROM)] == [
        "environment"
    ] * 3


def test_an_unknown_provider_in_the_environment_is_refused(library_dir: Path) -> None:
    with pytest.raises(ValueError, match="email_provider"):
        Settings(database_url="sqlite://", library_dir=library_dir, email_provider="sendgrid")


# --- the API ---------------------------------------------------------------


@pytest.fixture(name="outbox")
def outbox_fixture() -> list:
    return []


def _client(
    session: Session, env: Settings, as_user: User, outbox: list
) -> Generator[TestClient, None, None]:
    def recording_mailer():
        def send(message, account):
            outbox.append((message, account))

        return send

    yield from _build_client(session, env, as_user, extra_overrides={get_mailer: recording_mailer})


@pytest.fixture(name="admin_client")
def admin_client_fixture(
    session: Session, settings: Settings, admin_user: User, outbox: list
) -> Generator[TestClient, None, None]:
    yield from _client(session, settings, admin_user, outbox)


def test_the_api_shows_resend_without_the_key(admin_client: TestClient) -> None:
    response = admin_client.patch("/settings", json=RESEND_SETUP)

    body = response.json()
    assert body["email_provider"] == "resend"
    assert body["resend_from"] == "libra@mylibra.test"
    assert body["resend_api_key_set"] is True
    assert body["mail_configured"] is True
    assert body["mail_sources"][RESEND_API_KEY] == "settings"
    assert API_KEY not in response.text
    assert API_KEY not in admin_client.get("/settings").text


def test_with_nothing_set_smtp_is_the_provider(admin_client: TestClient) -> None:
    body = admin_client.get("/settings").json()

    assert body["email_provider"] == "smtp"
    assert body["resend_api_key_set"] is False
    assert body["mail_sources"][EMAIL_PROVIDER] is None


def test_another_provider_is_422(admin_client: TestClient) -> None:
    response = admin_client.patch("/settings", json={EMAIL_PROVIDER: "sendgrid"})

    assert response.status_code == 422


def test_a_test_email_with_resend_and_no_key_is_503(admin_client: TestClient, outbox: list) -> None:
    admin_client.patch("/settings", json={**RESEND_SETUP, RESEND_API_KEY: None})

    response = admin_client.post("/settings/test-email", json={"to": "a@example.test"})

    assert response.status_code == 503
    assert outbox == []


def test_a_book_goes_out_through_resend(
    session: Session,
    admin_client: TestClient,
    settings: Settings,
    user: User,
    outbox: list,
    tmp_path: Path,
) -> None:
    admin_client.patch("/settings", json=RESEND_SETUP)
    user.kindle_email = "reader@kindle.com"
    session.add(user)
    session.commit()
    book_id = admin_client.post(
        "/books/upload",
        files={"file": ("dune.epub", epub_bytes(tmp_path), "application/epub+zip")},
    ).json()["id"]

    reader = next(_client(session, settings, user, outbox))
    assert reader.post(f"/books/{book_id}/send-to-kindle").status_code == 202
    assert reader.get("/auth/me").json()["kindle_sender"] == "libra@mylibra.test"

    message, account = outbox[0]
    assert isinstance(account, ResendAccount)
    assert message["From"] == "libra@mylibra.test"
