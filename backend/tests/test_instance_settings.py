"""Instance settings: kept in the database only, changed by an admin, the API key never shown."""

import io
import logging
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app import instance_settings
from app.cli import main
from app.config import Settings, get_settings
from app.db import get_engine, init_db
from app.instance_settings import (
    DEFAULTS,
    EMAIL_PROVIDER,
    LIBRARIAN_ENABLED,
    LLM_API_KEY,
    LLM_MODEL,
    MAIL_FIELDS,
    SMTP_FROM,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_STARTTLS,
    SettingError,
    load,
    seed_defaults,
    update,
)
from app.logging_config import LOGGER_NAMESPACE
from app.models import Setting

API_KEY = "sk-llm-secret-do-not-leak"

# What `GET /settings` answers on a new install with no mail account anywhere:
# the SMTP port and STARTTLS are the environment defaults, from nowhere.
DEFAULT_READ = {
    "librarian_enabled": DEFAULTS[LIBRARIAN_ENABLED],
    "llm_model": DEFAULTS[LLM_MODEL],
    "llm_api_key_set": False,
    "smtp_host": None,
    "smtp_port": Settings.model_fields[SMTP_PORT].default,
    "smtp_username": None,
    "smtp_password_set": False,
    "smtp_from": None,
    "smtp_starttls": Settings.model_fields[SMTP_STARTTLS].default,
    "email_provider": Settings.model_fields[EMAIL_PROVIDER].default,
    "resend_api_key_set": False,
    "resend_from": None,
    "mail_sources": dict.fromkeys(MAIL_FIELDS),
    "mail_configured": False,
}


def test_the_first_start_writes_every_default_once(session: Session) -> None:
    assert seed_defaults(session) == list(DEFAULTS)
    update(session, {LLM_MODEL: "another-model"})

    assert seed_defaults(session) == []
    assert load(session).llm_model == "another-model"
    assert {row.key for row in session.exec(select(Setting)).all()} == set(DEFAULTS)


def test_a_setting_not_stored_yet_reads_as_its_default(session: Session) -> None:
    current = load(session)

    assert current.librarian_enabled is DEFAULTS[LIBRARIAN_ENABLED]
    assert current.llm_model == DEFAULTS[LLM_MODEL]
    assert current.llm_api_key is None
    assert current.llm_connected is False


def test_an_api_key_is_kept_hidden_and_an_empty_one_removes_it(session: Session) -> None:
    current = update(session, {LLM_API_KEY: API_KEY})

    assert current.llm_connected is True
    assert current.llm_api_key.get_secret_value() == API_KEY
    assert API_KEY not in repr(current)
    assert update(session, {LLM_API_KEY: ""}).llm_api_key is None


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"no_such_setting": 1}, "no such setting: no_such_setting"),
        ({LLM_MODEL: ""}, "refused value for: llm_model"),
        ({LIBRARIAN_ENABLED: "maybe"}, "refused value for: librarian_enabled"),
    ],
)
def test_a_refused_change_stores_nothing(session: Session, changes: dict, message: str) -> None:
    with pytest.raises(SettingError, match=message):
        update(session, {LLM_API_KEY: API_KEY, **changes})

    assert load(session).llm_api_key is None


def test_a_refused_secret_is_not_in_the_message(session: Session) -> None:
    with pytest.raises(SettingError) as caught:
        update(session, {LLM_API_KEY: 12345})

    assert "12345" not in str(caught.value)


def test_an_admin_reads_the_settings_and_sees_only_whether_the_key_is_set(
    admin_client: TestClient,
) -> None:
    response = admin_client.get("/settings")

    assert response.status_code == 200
    assert response.json() == DEFAULT_READ


def test_an_admin_changes_only_what_is_sent_and_the_key_never_comes_back(
    admin_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    logging.getLogger(LOGGER_NAMESPACE).propagate = True
    caplog.set_level(logging.INFO, logger=LOGGER_NAMESPACE)
    try:
        changed = admin_client.patch(
            "/settings", json={"librarian_enabled": True, "llm_api_key": API_KEY}
        )
        read = admin_client.get("/settings")
    finally:
        logging.getLogger(LOGGER_NAMESPACE).propagate = False

    assert changed.status_code == 200
    assert (
        changed.json()
        == read.json()
        == {**DEFAULT_READ, "librarian_enabled": True, "llm_api_key_set": True}
    )
    assert API_KEY not in changed.text + read.text
    assert API_KEY not in caplog.text
    assert "llm_api_key" in caplog.text


def test_an_admin_removes_the_key_with_null(admin_client: TestClient) -> None:
    admin_client.patch("/settings", json={"llm_api_key": API_KEY})

    response = admin_client.patch("/settings", json={"llm_api_key": None})

    assert response.json()["llm_api_key_set"] is False


def test_a_refused_value_is_answered_with_422(admin_client: TestClient) -> None:
    response = admin_client.patch("/settings", json={"llm_model": ""})

    assert response.status_code == 422
    assert admin_client.get("/settings").json()["llm_model"] == DEFAULTS[LLM_MODEL]


def test_a_reader_can_neither_read_nor_change_the_settings(client: TestClient) -> None:
    assert client.get("/settings").status_code == 403
    assert client.patch("/settings", json={"librarian_enabled": True}).status_code == 403


@pytest.fixture(name="fresh_install")
def fresh_install_fixture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[None, None, None]:
    """A real database file, as the server and the CLI open it."""
    monkeypatch.setenv("LIBRA_DATABASE_URL", f"sqlite:///{tmp_path / 'fresh.db'}")
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


def stored() -> instance_settings.InstanceSettings:
    with Session(get_engine()) as session:
        return load(session)


def test_the_server_start_writes_the_defaults(fresh_install: None) -> None:
    init_db()

    with Session(get_engine()) as session:
        assert {row.key for row in session.exec(select(Setting)).all()} == set(DEFAULTS)


def test_the_cli_shows_and_sets_a_setting(
    fresh_install: None, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["settings", "set", LIBRARIAN_ENABLED, "true"]) == 0
    assert main(["settings", "set", LLM_MODEL, "another-model"]) == 0
    assert main(["settings", "set", LIBRARIAN_ENABLED, "yes"]) == 1
    assert main(["settings", "show"]) == 0

    out, err = capsys.readouterr()
    assert "librarian_enabled = True" in out
    assert "llm_model = another-model" in out
    assert "llm_api_key = not set" in out
    assert "librarian_enabled takes true or false" in err
    assert stored().librarian_enabled is True


def test_the_cli_never_takes_the_key_as_an_argument(
    fresh_install: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["settings", "set", LLM_API_KEY, API_KEY]) == 1
    assert "is a secret" in capsys.readouterr().err
    assert stored().llm_api_key is None

    monkeypatch.setattr("sys.stdin", io.StringIO(API_KEY + "\n"))
    assert main(["settings", "set", LLM_API_KEY]) == 0
    assert main(["settings", "show"]) == 0

    out = capsys.readouterr().out
    assert "llm_api_key = set" in out
    assert API_KEY not in out
    assert stored().llm_api_key.get_secret_value() == API_KEY


def test_the_cli_sets_the_mail_account_and_asks_for_its_password(
    fresh_install: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["settings", "set", SMTP_FROM, "books@example.test"]) == 0
    assert main(["settings", "set", SMTP_HOST, "mail.example.test"]) == 0
    assert main(["settings", "set", SMTP_PORT, "2525"]) == 0
    assert main(["settings", "set", SMTP_PASSWORD, API_KEY]) == 1
    monkeypatch.setattr("sys.stdin", io.StringIO(API_KEY + "\n"))
    assert main(["settings", "set", SMTP_PASSWORD]) == 0
    assert main(["settings", "show"]) == 0

    out = capsys.readouterr().out
    assert "smtp_password = set" in out
    assert API_KEY not in out
    assert stored().smtp_port == 2525
    assert stored().smtp_password.get_secret_value() == API_KEY

    # An empty value takes the field back to its LIBRA_SMTP_* value.
    assert main(["settings", "set", SMTP_PORT, ""]) == 0
    assert stored().smtp_port is None
