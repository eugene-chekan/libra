"""The mail account set on the admin page, and how it relates to the environment.

The rule (docs/specs/smtp-settings.md): each SMTP field takes the value saved
here if there is one, and otherwise its `LIBRA_SMTP_*` value.
"""

from collections.abc import Generator
from email.message import EmailMessage
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings
from app.instance_settings import (
    MAIL_FIELDS,
    SMTP_FIELDS,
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


# --- each field on its own -------------------------------------------------


def test_with_nothing_stored_the_environment_account_is_used(
    session: Session, smtp_settings: Settings
) -> None:
    account = load(session).mail_account(smtp_settings)

    assert account == SmtpAccount(
        host=smtp_settings.smtp_host,
        port=smtp_settings.smtp_port,
        username=smtp_settings.smtp_username,
        password=ENV_PASSWORD,
        from_address=smtp_settings.smtp_from,
        starttls=smtp_settings.smtp_starttls,
        timeout_seconds=smtp_settings.smtp_timeout_seconds,
    )


def test_a_stored_field_wins_and_the_others_come_from_the_environment(
    session: Session, smtp_settings: Settings
) -> None:
    """A stored server keeps the environment's login: each field is chosen on its own."""
    update(session, {SMTP_HOST: "mail.stored.test", SMTP_PORT: 465})

    account = load(session).mail_account(smtp_settings)

    assert account is not None
    assert (account.host, account.port) == ("mail.stored.test", 465)
    assert account.username == smtp_settings.smtp_username
    assert account.password == ENV_PASSWORD
    assert account.from_address == smtp_settings.smtp_from


def test_a_whole_stored_account_takes_nothing_from_the_environment(
    session: Session, smtp_settings: Settings
) -> None:
    update(session, STORED_ACCOUNT)

    account = load(session).mail_account(smtp_settings)

    assert account == SmtpAccount(
        host=STORED_ACCOUNT[SMTP_HOST],
        port=STORED_ACCOUNT[SMTP_PORT],
        username=STORED_ACCOUNT[SMTP_USERNAME],
        password=STORED_PASSWORD,
        from_address=STORED_ACCOUNT[SMTP_FROM],
        starttls=STORED_ACCOUNT[SMTP_STARTTLS],
        timeout_seconds=smtp_settings.smtp_timeout_seconds,
    )


def test_removing_one_stored_field_gives_it_back_to_the_environment(
    session: Session, smtp_settings: Settings
) -> None:
    update(session, STORED_ACCOUNT)

    update(session, {SMTP_PASSWORD: None, SMTP_PORT: None})

    account = load(session).mail_account(smtp_settings)
    assert account is not None
    assert account.password == ENV_PASSWORD
    assert account.port == smtp_settings.smtp_port
    assert account.host == STORED_ACCOUNT[SMTP_HOST]


def test_the_sources_say_where_each_field_comes_from(
    session: Session, smtp_settings: Settings
) -> None:
    update(session, {SMTP_HOST: "mail.stored.test"})

    sources = load(session).mail_sources(smtp_settings)

    # The fixture's environment sets no port and no STARTTLS: their defaults apply.
    assert {key: sources[key] for key in SMTP_FIELDS} == {
        SMTP_HOST: "settings",
        SMTP_PORT: None,
        SMTP_USERNAME: "environment",
        SMTP_PASSWORD: "environment",
        SMTP_FROM: "environment",
        SMTP_STARTTLS: None,
    }


def test_with_no_server_or_no_sender_anywhere_there_is_no_account(
    session: Session, settings: Settings
) -> None:
    assert load(session).mail_account(settings) is None

    update(session, {SMTP_HOST: "mail.stored.test"})

    assert load(session).mail_account(settings) is None


def test_the_password_is_not_in_the_account_repr(session: Session, settings: Settings) -> None:
    update(session, STORED_ACCOUNT)

    assert STORED_PASSWORD not in repr(load(session).mail_account(settings))


# --- what may be stored ----------------------------------------------------


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({**STORED_ACCOUNT, SMTP_FROM: "not an address"}, "smtp_from"),
        ({**STORED_ACCOUNT, SMTP_PORT: 0}, "smtp_port"),
        ({**STORED_ACCOUNT, SMTP_PORT: 70000}, "smtp_port"),
        ({**STORED_ACCOUNT, SMTP_STARTTLS: "maybe"}, "smtp_starttls"),
    ],
)
def test_a_refused_field_stores_nothing(session: Session, changes: dict, message: str) -> None:
    with pytest.raises(SettingError, match=message):
        update(session, changes)

    assert load(session).smtp_host is None


def test_blank_text_is_stored_as_not_set(session: Session) -> None:
    stored = update(
        session, {**STORED_ACCOUNT, SMTP_USERNAME: "  ", SMTP_HOST: " mail.test ", SMTP_FROM: ""}
    )

    assert stored.smtp_username is None
    assert stored.smtp_from is None
    assert stored.smtp_host == "mail.test"


# --- the API ---------------------------------------------------------------


def test_the_fields_show_the_environment_values_and_where_they_come_from(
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
            "mail_configured": True,
        }.items()
    )
    assert response.json()["mail_sources"][SMTP_PASSWORD] == "environment"
    assert ENV_PASSWORD not in response.text


def test_saving_one_field_changes_only_that_field(
    admin_env_client: TestClient, smtp_settings: Settings
) -> None:
    body = admin_env_client.patch("/settings", json={SMTP_PORT: 2525}).json()

    assert body["smtp_port"] == 2525
    assert body["mail_sources"][SMTP_PORT] == "settings"
    assert body["smtp_host"] == smtp_settings.smtp_host
    assert body["mail_sources"][SMTP_HOST] == "environment"


def test_null_gives_one_field_back_to_the_environment(
    admin_env_client: TestClient, smtp_settings: Settings
) -> None:
    admin_env_client.patch("/settings", json=STORED_ACCOUNT)

    body = admin_env_client.patch("/settings", json={SMTP_FROM: None}).json()

    assert body["smtp_from"] == smtp_settings.smtp_from
    assert body["mail_sources"][SMTP_FROM] == "environment"
    assert body["smtp_host"] == STORED_ACCOUNT[SMTP_HOST]


def test_with_nothing_set_the_fields_are_empty_and_delivery_is_off(
    admin_mail_client: TestClient,
) -> None:
    body = admin_mail_client.get("/settings").json()

    assert body["smtp_host"] is None
    assert body["smtp_from"] is None
    assert body["smtp_password_set"] is False
    assert body["mail_configured"] is False
    assert body["mail_sources"] == dict.fromkeys(MAIL_FIELDS)


def test_a_server_alone_is_saved_but_delivery_stays_off(admin_mail_client: TestClient) -> None:
    response = admin_mail_client.patch("/settings", json={SMTP_HOST: "mail.stored.test"})

    assert response.status_code == 200
    assert response.json()["smtp_host"] == "mail.stored.test"
    assert response.json()["mail_configured"] is False


def test_the_reader_is_told_the_sender_in_use(
    session: Session, admin_env_client: TestClient, smtp_settings: Settings, user: User
) -> None:
    admin_env_client.patch("/settings", json={SMTP_FROM: "books@stored.test"})
    # The admin's save committed the shared session, which leaves `user` unloaded.
    session.refresh(user)

    reader = next(_build_client(session, smtp_settings, user))

    assert reader.get("/auth/me").json()["kindle_sender"] == "books@stored.test"


def test_a_book_goes_out_through_the_account_in_use(
    session: Session,
    admin_env_client: TestClient,
    user: User,
    outbox: list,
    smtp_settings: Settings,
    tmp_path: Path,
) -> None:
    admin_env_client.patch("/settings", json={SMTP_HOST: "mail.stored.test"})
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
    assert account.host == "mail.stored.test"
    assert account.password == ENV_PASSWORD
    assert message["From"] == smtp_settings.smtp_from


def test_no_settings_response_carries_a_password(admin_env_client: TestClient) -> None:
    responses = [
        admin_env_client.get("/settings"),
        admin_env_client.patch("/settings", json=STORED_ACCOUNT),
        admin_env_client.get("/settings"),
        admin_env_client.patch("/settings", json={SMTP_PORT: -1, SMTP_PASSWORD: "x"}),
        admin_env_client.patch("/settings", json={SMTP_PASSWORD: None}),
        admin_env_client.post("/settings/test-email", json={"to": "admin@example.test"}),
    ]

    for response in responses:
        assert STORED_PASSWORD not in response.text
        assert ENV_PASSWORD not in response.text


def test_the_admin_removes_the_stored_password(admin_mail_client: TestClient) -> None:
    admin_mail_client.patch("/settings", json=STORED_ACCOUNT)

    response = admin_mail_client.patch("/settings", json={SMTP_PASSWORD: ""})

    assert response.json()["smtp_password_set"] is False
    assert response.json()["mail_sources"][SMTP_PASSWORD] is None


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
    assert account.host == smtp_settings.smtp_host


def test_a_test_email_uses_the_saved_fields(admin_env_client: TestClient, outbox: list) -> None:
    admin_env_client.patch("/settings", json=STORED_ACCOUNT)

    admin_env_client.post("/settings/test-email", json={"to": "admin@example.test"})

    message, account = outbox[0]
    assert account.host == STORED_ACCOUNT[SMTP_HOST]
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
