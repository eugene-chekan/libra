"""The account commands.

`create-admin` is the only way an account exists before any account exists, so these run
against a real database rather than the in-memory fixture the API tests use.
"""

import io
from collections.abc import Generator
from pathlib import Path

import pytest
from sqlmodel import Session, select

from app.auth import issue_session, verify_password
from app.cli import main
from app.config import get_settings
from app.db import get_engine
from app.models import User, UserSession


@pytest.fixture(name="fresh_install")
def fresh_install_fixture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[Path, None, None]:
    """An empty database directory, as on a brand new install."""
    db_path = tmp_path / "fresh.db"
    monkeypatch.setenv("LIBRA_DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("LIBRA_ADMIN_PASSWORD", "bootstrap-password")
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield db_path
    get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


def _users() -> list[User]:
    with Session(get_engine()) as session:
        return list(session.exec(select(User)).all())


def test_create_admin_bootstraps_an_account(fresh_install: Path) -> None:
    """Runs the migrations itself: this is plausibly the first command ever
    run against the install, so no schema exists yet."""
    assert main(["create-admin", "--username", "Keeper"]) == 0

    users = _users()
    assert len(users) == 1
    assert users[0].username == "keeper"  # normalised
    assert users[0].is_admin is True


def test_the_bootstrap_password_is_hashed_not_stored(fresh_install: Path) -> None:
    main(["create-admin", "--username", "keeper"])

    stored = _users()[0].password_hash
    assert "bootstrap-password" not in stored
    assert stored.startswith("$argon2")
    assert verify_password(stored, "bootstrap-password")


def test_create_admin_refuses_an_existing_username(fresh_install: Path) -> None:
    assert main(["create-admin", "--username", "keeper"]) == 0
    assert main(["create-admin", "--username", "KEEPER"]) == 1

    assert len(_users()) == 1


def test_create_admin_rejects_an_empty_username(fresh_install: Path) -> None:
    """Refused before the database is even created — validation comes before
    any side effect, so a bad invocation leaves nothing behind."""
    assert main(["create-admin", "--username", "   "]) == 1
    assert not fresh_install.exists()


def test_if_missing_bootstraps_when_the_install_is_empty(fresh_install: Path) -> None:
    assert main(["create-admin", "--username", "keeper", "--if-missing"]) == 0
    assert len(_users()) == 1


def test_if_missing_leaves_an_existing_install_alone(fresh_install: Path) -> None:
    """`scripts/run.sh` runs this on every boot, not only the first."""
    main(["create-admin", "--username", "keeper"])

    assert main(["create-admin", "--username", "keeper", "--if-missing"]) == 0
    assert len(_users()) == 1


def test_if_missing_asks_about_the_install_not_the_name(fresh_install: Path) -> None:
    """A per-name check would add a second admin the first time the script ran
    with a different username — silently, and with full privileges."""
    main(["create-admin", "--username", "keeper"])

    assert main(["create-admin", "--username", "someone-else", "--if-missing"]) == 0
    assert [u.username for u in _users()] == ["keeper"]


def test_without_if_missing_a_duplicate_name_still_fails(fresh_install: Path) -> None:
    main(["create-admin", "--username", "keeper"])

    assert main(["create-admin", "--username", "keeper"]) == 1
    assert len(_users()) == 1


class _Terminal(io.StringIO):
    """Standard input that says a person is typing."""

    def isatty(self) -> bool:
        return True


def _reset(monkeypatch: pytest.MonkeyPatch, piped: str, username: str = "keeper") -> int:
    """Run `reset-password` with the password on standard input."""
    monkeypatch.setattr("sys.stdin", io.StringIO(piped))
    return main(["reset-password", "--username", username])


def _password_is(password: str) -> bool:
    return verify_password(_users()[0].password_hash, password)


def test_reset_password_sets_the_new_one(
    fresh_install: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    main(["create-admin", "--username", "keeper"])

    assert _reset(monkeypatch, "a new one\n", username=" Keeper ") == 0

    assert _password_is("a new one")
    assert "a new one" not in capsys.readouterr().out


def test_reset_password_ignores_the_bootstrap_variable(
    fresh_install: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A host may keep `LIBRA_ADMIN_PASSWORD` set for good, and nobody asked for that one."""
    main(["create-admin", "--username", "keeper"])
    monkeypatch.setenv("LIBRA_ADMIN_PASSWORD", "from-the-environment")

    _reset(monkeypatch, "typed\n")

    assert _password_is("typed")


def test_reset_password_signs_the_account_out_and_nobody_else(
    fresh_install: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    main(["create-admin", "--username", "keeper"])
    main(["create-admin", "--username", "other"])
    with Session(get_engine()) as session:
        ids = {user.username: user.id for user in session.exec(select(User)).all()}
        for user in session.exec(select(User)).all():
            issue_session(session, user, get_settings())
            issue_session(session, user, get_settings())

    _reset(monkeypatch, "typed\n")

    with Session(get_engine()) as session:
        left = [row.user_id for row in session.exec(select(UserSession)).all()]
    assert left == [ids["other"], ids["other"]]


def test_reset_password_keeps_the_old_one_when_the_new_is_empty(
    fresh_install: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    main(["create-admin", "--username", "keeper"])

    assert _reset(monkeypatch, "\n") == 1

    assert _password_is("bootstrap-password")


def test_reset_password_refuses_an_unknown_name_before_it_asks(
    fresh_install: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    main(["create-admin", "--username", "keeper"])
    monkeypatch.setattr("sys.stdin", _Terminal())
    monkeypatch.setattr("getpass.getpass", lambda _: pytest.fail("asked for a password"))

    assert main(["reset-password", "--username", "kepeer"]) == 1

    assert "kepeer" in capsys.readouterr().err
    assert [user.username for user in _users()] == ["keeper"]


@pytest.mark.parametrize(
    ("typed", "code", "password"),
    [(["new", "new"], 0, "new"), (["new", "nwe"], 1, "bootstrap-password")],
)
def test_reset_password_asks_twice_in_a_terminal(
    fresh_install: Path,
    monkeypatch: pytest.MonkeyPatch,
    typed: list[str],
    code: int,
    password: str,
) -> None:
    main(["create-admin", "--username", "keeper"])
    monkeypatch.setattr("sys.stdin", _Terminal())
    answers = iter(typed)
    monkeypatch.setattr("getpass.getpass", lambda _: next(answers))

    assert main(["reset-password", "--username", "keeper"]) == code

    assert _password_is(password)
