"""The mail account set on the admin page, and how it relates to the environment.

The rule (docs/specs/smtp-settings.md): a stored server wins, the environment
is the fallback, and the two are never mixed.
"""

from collections.abc import Generator
from email.message import EmailMessage
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings
from app.instance_settings import (
    SMTP_FROM,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_STARTTLS,
    SMTP_USERNAME,
    SettingError,
    load,
    update,
)
from app.mailer import SendFailedError, SmtpAccount, get_mailer
from app.models import User
from tests.conftest import SMTP_PASSWORD as ENV_PASSWORD
from tests.conftest import _build_client
from tests.epub_factory import epub_bytes

STORED_PASSWORD = "stored-smtp-secret-do-not-leak"

STORED_ACCOUNT = {
    SMTP_HOST: "mail.stored.test",
    SMTP_PORT: 465,
    SMTP_USERNAME: "stored-user",
    SMTP_PASSWORD: STORED_PASSWORD,
    SMTP_FROM: "books@stored.test",
    SMTP_STARTTLS: False,
}


@pytest.fixture(name="outbox")
def outbox_fixture() -> list[tuple[EmailMessage, SmtpAccount]]:
    """Each message handed to the mail server, with the account it went through."""
    return []


def _client(
    session: Session, env: Settings, as_user: User, outbox: list
) -> Generator[TestClient, None, None]:
    def recording_mailer():
        def send(message, account):
            outbox.append((message, account))

        return send

    yield from _build_client(session, env, as_user, extra_overrides={get_mailer: recording_mailer})


@pytest.fixture(name="admin_mail_client")
def admin_mail_client_fixture(
    session: Session, settings: Settings, admin_user: User, outbox: list
) -> Generator[TestClient, None, None]:
    """An admin, on a server with no mail account in the environment."""
    yield from _client(session, settings, admin_user, outbox)


@pytest.fixture(name="admin_env_client")
def admin_env_client_fixture(
    session: Session, smtp_settings: Settings, admin_user: User, outbox: list
) -> Generator[TestClient, None, None]:
    """An admin, on a server whose environment sets a mail account."""
    yield from _client(session, smtp_settings, admin_user, outbox)


# --- which account is used -------------------------------------------------


def test_with_nothing_stored_the_environment_account_is_used(
    session: Session, smtp_settings: Settings
) -> None:
    account = load(session).smtp_account(smtp_settings)

    assert account is not None
    assert account.source == "environment"
    assert account.host == smtp_settings.smtp_host
    assert account.password == ENV_PASSWORD


def test_a_stored_server_wins_and_takes_nothing_from_the_environment(
    session: Session, smtp_settings: Settings
) -> None:
    """With no stored password the account has none: it never takes the environment one."""
    update(session, {**STORED_ACCOUNT, SMTP_PASSWORD: None})

    account = load(session).smtp_account(smtp_settings)

    assert account == SmtpAccount(
        host=STORED_ACCOUNT[SMTP_HOST],
        port=STORED_ACCOUNT[SMTP_PORT],
        username=STORED_ACCOUNT[SMTP_USERNAME],
        password=None,
        from_address=STORED_ACCOUNT[SMTP_FROM],
        starttls=STORED_ACCOUNT[SMTP_STARTTLS],
        timeout_seconds=smtp_settings.smtp_timeout_seconds,
        source="settings",
    )


def test_clearing_the_stored_server_goes_back_to_the_environment(
    session: Session, smtp_settings: Settings
) -> None:
    update(session, STORED_ACCOUNT)

    update(session, {SMTP_HOST: ""})

    account = load(session).smtp_account(smtp_settings)
    assert account is not None and account.source == "environment"
    assert load(session).smtp_from == STORED_ACCOUNT[SMTP_FROM]


def test_with_no_account_anywhere_there_is_none(session: Session, settings: Settings) -> None:
    assert load(session).smtp_account(settings) is None


def test_a_stored_sender_alone_does_not_hide_the_environment(
    session: Session, smtp_settings: Settings
) -> None:
    update(session, {SMTP_FROM: "books@stored.test"})

    account = load(session).smtp_account(smtp_settings)

    assert account is not None and account.from_address == smtp_settings.smtp_from


def test_the_password_is_not_in_the_account_repr(session: Session, settings: Settings) -> None:
    update(session, STORED_ACCOUNT)

    assert STORED_PASSWORD not in repr(load(session).smtp_account(settings))


# --- what may be stored ----------------------------------------------------


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({SMTP_HOST: "mail.stored.test"}, "smtp_from"),
        ({**STORED_ACCOUNT, SMTP_FROM: "not an address"}, "smtp_from"),
        ({**STORED_ACCOUNT, SMTP_FROM: ""}, "smtp_from"),
        ({**STORED_ACCOUNT, SMTP_PORT: 0}, "smtp_port"),
        ({**STORED_ACCOUNT, SMTP_PORT: 70000}, "smtp_port"),
    ],
)
def test_a_refused_account_stores_nothing(session: Session, changes: dict, message: str) -> None:
    with pytest.raises(SettingError, match=message):
        update(session, changes)

    assert load(session).smtp_host is None


def test_a_missing_sender_says_why(session: Session) -> None:
    with pytest.raises(SettingError, match="a mail server needs a sender address"):
        update(session, {SMTP_HOST: "mail.stored.test"})


def test_blank_text_is_stored_as_not_set(session: Session) -> None:
    stored = update(session, {**STORED_ACCOUNT, SMTP_USERNAME: "  ", SMTP_HOST: " mail.test "})

    assert stored.smtp_username is None
    assert stored.smtp_host == "mail.test"


# --- the API ---------------------------------------------------------------


def test_the_admin_sees_which_account_is_in_use(admin_env_client: TestClient) -> None:
    assert admin_env_client.get("/settings").json()["smtp_in_use"] == "environment"

    changed = admin_env_client.patch("/settings", json=STORED_ACCOUNT)

    assert changed.status_code == 200
    assert (
        changed.json().items()
        >= {
            "smtp_host": STORED_ACCOUNT[SMTP_HOST],
            "smtp_port": STORED_ACCOUNT[SMTP_PORT],
            "smtp_username": STORED_ACCOUNT[SMTP_USERNAME],
            "smtp_password_set": True,
            "smtp_from": STORED_ACCOUNT[SMTP_FROM],
            "smtp_starttls": STORED_ACCOUNT[SMTP_STARTTLS],
            "smtp_in_use": "settings",
        }.items()
    )


def test_the_fields_show_the_environment_account_while_it_is_in_use(
    admin_env_client: TestClient, smtp_settings: Settings
) -> None:
    response = admin_env_client.get("/settings")

    assert (
        response.json().items()
        >= {
            "smtp_host": smtp_settings.smtp_host,
            "smtp_port": smtp_settings.smtp_port,
            "smtp_username": smtp_settings.smtp_username,
            "smtp_password_set": True,
            "smtp_from": smtp_settings.smtp_from,
            "smtp_starttls": smtp_settings.smtp_starttls,
            "smtp_in_use": "environment",
        }.items()
    )
    assert ENV_PASSWORD not in response.text


def test_the_fields_show_the_environment_again_after_going_back_to_it(
    admin_env_client: TestClient, smtp_settings: Settings
) -> None:
    admin_env_client.patch("/settings", json={**STORED_ACCOUNT, SMTP_PASSWORD: None})

    body = admin_env_client.patch("/settings", json={SMTP_HOST: None}).json()

    assert body["smtp_in_use"] == "environment"
    assert body["smtp_host"] == smtp_settings.smtp_host
    assert body["smtp_from"] == smtp_settings.smtp_from
    # The environment's password, not the stored account's missing one.
    assert body["smtp_password_set"] is True


def test_with_no_account_in_use_the_fields_show_the_saved_values(
    admin_mail_client: TestClient,
) -> None:
    body = admin_mail_client.patch("/settings", json={SMTP_FROM: "books@stored.test"}).json()

    assert body["smtp_in_use"] is None
    assert body["smtp_host"] is None
    assert body["smtp_from"] == "books@stored.test"


def test_the_reader_is_told_the_sender_of_the_account_in_use(
    session: Session, admin_env_client: TestClient, smtp_settings: Settings, user: User
) -> None:
    admin_env_client.patch("/settings", json=STORED_ACCOUNT)
    # The admin's save committed the shared session, which leaves `user` unloaded.
    session.refresh(user)

    reader = next(_build_client(session, smtp_settings, user))

    assert reader.get("/auth/me").json()["kindle_sender"] == STORED_ACCOUNT[SMTP_FROM]


def test_a_book_goes_out_through_the_stored_account(
    session: Session,
    admin_env_client: TestClient,
    user: User,
    outbox: list,
    smtp_settings: Settings,
    tmp_path: Path,
) -> None:
    admin_env_client.patch("/settings", json=STORED_ACCOUNT)
    user.kindle_email = "reader@kindle.com"
    session.add(user)
    session.commit()
    body = epub_bytes(tmp_path)
    book_id = admin_env_client.post(
        "/books/upload", files={"file": ("dune.epub", body, "application/epub+zip")}
    ).json()["id"]

    reader = next(_client(session, smtp_settings, user, outbox))
    assert reader.post(f"/books/{book_id}/send-to-kindle").status_code == 202

    message, account = outbox[0]
    assert account.source == "settings"
    assert message["From"] == STORED_ACCOUNT[SMTP_FROM]


def test_no_settings_response_carries_a_password(admin_env_client: TestClient) -> None:
    responses = [
        admin_env_client.get("/settings"),
        admin_env_client.patch("/settings", json=STORED_ACCOUNT),
        admin_env_client.get("/settings"),
        admin_env_client.patch("/settings", json={SMTP_PORT: -1, SMTP_PASSWORD: "x"}),
        admin_env_client.post("/settings/test-email", json={"to": "admin@example.test"}),
    ]

    for response in responses:
        assert STORED_PASSWORD not in response.text
        assert ENV_PASSWORD not in response.text


def test_the_admin_removes_the_stored_password(admin_mail_client: TestClient) -> None:
    admin_mail_client.patch("/settings", json=STORED_ACCOUNT)

    response = admin_mail_client.patch("/settings", json={SMTP_PASSWORD: ""})

    assert response.json()["smtp_password_set"] is False
    assert response.json()["smtp_in_use"] == "settings"


def test_a_host_without_a_sender_is_422(admin_mail_client: TestClient) -> None:
    response = admin_mail_client.patch("/settings", json={SMTP_HOST: "mail.stored.test"})

    assert response.status_code == 422
    assert "a mail server needs a sender address" in response.json()["detail"]
    assert admin_mail_client.get("/settings").json()["smtp_host"] is None


# --- the test email --------------------------------------------------------


def test_a_test_email_goes_to_the_address_given_through_the_account_in_use(
    admin_env_client: TestClient, outbox: list, smtp_settings: Settings
) -> None:
    response = admin_env_client.post("/settings/test-email", json={"to": " admin@example.test "})

    assert response.status_code == 202
    assert response.json()["sent_to"] == "admin@example.test"
    message, account = outbox[0]
    assert message["To"] == "admin@example.test"
    assert message["From"] == smtp_settings.smtp_from
    assert account.source == "environment"


def test_a_test_email_uses_the_saved_account(admin_env_client: TestClient, outbox: list) -> None:
    admin_env_client.patch("/settings", json=STORED_ACCOUNT)

    admin_env_client.post("/settings/test-email", json={"to": "admin@example.test"})

    message, account = outbox[0]
    assert account.source == "settings"
    assert message["From"] == STORED_ACCOUNT[SMTP_FROM]


def test_a_test_email_with_no_account_is_503_and_sends_nothing(
    admin_mail_client: TestClient, outbox: list
) -> None:
    response = admin_mail_client.post("/settings/test-email", json={"to": "admin@example.test"})

    assert response.status_code == 503
    assert outbox == []


def test_a_test_email_to_a_non_address_is_422_and_sends_nothing(
    admin_env_client: TestClient, outbox: list
) -> None:
    response = admin_env_client.post("/settings/test-email", json={"to": "admin"})

    assert response.status_code == 422
    assert outbox == []


def test_a_refused_test_email_is_502_with_the_mailer_message(
    session: Session, smtp_settings: Settings, admin_user: User
) -> None:
    def failing_mailer():
        def send(message, account):
            raise SendFailedError("The mail server rejected our credentials")

        return send

    admin = next(_build_client(session, smtp_settings, admin_user, {get_mailer: failing_mailer}))

    response = admin.post("/settings/test-email", json={"to": "admin@example.test"})

    assert response.status_code == 502
    assert response.json()["detail"] == "The mail server rejected our credentials"


def test_a_reader_cannot_send_a_test_email(
    session: Session, smtp_settings: Settings, user: User, outbox: list
) -> None:
    reader = next(_client(session, smtp_settings, user, outbox))

    assert reader.post("/settings/test-email", json={"to": "a@example.test"}).status_code == 403
    assert outbox == []
