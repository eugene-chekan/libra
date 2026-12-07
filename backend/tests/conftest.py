import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.config import Settings, get_settings

# A developer's backend/.env holds their own instance's settings, which may not
# even be valid on this branch. The suite must never read it. This runs before
# `app.main` is imported, because that import builds the settings.
Settings.model_config["env_file"] = None

from app import experiment, librarian  # noqa: E402
from app.auth import current_user, hash_password  # noqa: E402
from app.db import get_engine, get_session  # noqa: E402
from app.mailer import get_mailer  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import User  # noqa: E402
from rag.indexer import Indexer  # noqa: E402
from tests.fake_embedder import FakeEmbedder  # noqa: E402

# Known plaintext for the seeded accounts, so tests that exercise the real
# login path have something to send.
USER_PASSWORD = "correct-horse-battery-staple"
ADMIN_PASSWORD = "admin-horse-battery-staple"


@pytest.fixture(scope="session", autouse=True)
def isolate_real_settings(tmp_path_factory: pytest.TempPathFactory) -> Generator[None, None, None]:
    """Point the process-wide settings at a temp dir for the whole session.

    Per-test fixtures below override the session and settings *dependencies*,
    but app startup still calls `init_db()` against the real engine. Without
    this, running the suite would create a stray libra.db and library/ in the
    repo. The web dir points at a path that never exists: the run scripts put a
    client build in app/web/, and its mount at `/` would catch a route that a
    test adds after `create_app()`. Caches are cleared so the new env is picked
    up and again on the way out so nothing leaks into another session.
    """
    root = tmp_path_factory.mktemp("libra-session")
    os.environ["LIBRA_DATABASE_URL"] = f"sqlite:///{root / 'session.db'}"
    os.environ["LIBRA_LIBRARY_DIR"] = str(root / "library")
    os.environ["LIBRA_WEB_DIR"] = str(root / "no-client-build")
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    del os.environ["LIBRA_DATABASE_URL"]
    del os.environ["LIBRA_LIBRARY_DIR"]
    del os.environ["LIBRA_WEB_DIR"]
    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture(autouse=True)
def quiet_indexer(monkeypatch: pytest.MonkeyPatch) -> Indexer:
    """A fresh indexer for each test: it starts no thread and loads the fake model."""
    fresh = Indexer(lambda _: FakeEmbedder(), background=False)
    monkeypatch.setattr(librarian, "indexer", fresh)
    monkeypatch.setattr(experiment, "indexer", fresh)
    return fresh


@pytest.fixture(name="library_dir")
def library_dir_fixture(tmp_path: Path) -> Path:
    """A per-test library directory, so uploads never bleed between tests."""
    return tmp_path / "library"


@pytest.fixture(name="settings")
def settings_fixture(library_dir: Path) -> Settings:
    return Settings(database_url="sqlite://", library_dir=library_dir)


@pytest.fixture(name="session")
def session_fixture() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture(name="user")
def user_fixture(session: Session) -> User:
    user = User(username="reader", password_hash=hash_password(USER_PASSWORD))
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture(name="other_user")
def other_user_fixture(session: Session) -> User:
    """A second ordinary user.

    Required, not decorative: per-user state is only meaningfully tested by
    proving one reader cannot see or affect another's, and a single-user
    fixture set can assert isolation that does not exist.
    """
    user = User(username="roommate", password_hash=hash_password(USER_PASSWORD))
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture(name="other_client")
def other_client_fixture(
    session: Session, settings: Settings, other_user: User
) -> Generator[TestClient, None, None]:
    """Authenticated as the second ordinary user, sharing one database."""
    yield from _build_client(session, settings, other_user)


@pytest.fixture(name="admin_user")
def admin_user_fixture(session: Session) -> User:
    user = User(username="keeper", password_hash=hash_password(ADMIN_PASSWORD), is_admin=True)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def _build_client(
    session: Session,
    settings: Settings,
    as_user: User | None,
    extra_overrides: dict | None = None,
) -> Generator[TestClient, None, None]:
    app = create_app()

    def get_session_override() -> Generator[Session, None, None]:
        yield session

    app.dependency_overrides[get_session] = get_session_override
    app.dependency_overrides[get_settings] = lambda: settings
    for dependency, replacement in (extra_overrides or {}).items():
        app.dependency_overrides[dependency] = replacement
    if as_user is not None:
        # Overriding `current_user` also covers `require_admin`, which depends
        # on it — so an admin-only route still genuinely checks `is_admin`
        # against whichever user was injected, rather than being waved past.
        app.dependency_overrides[current_user] = lambda: as_user

    # The endpoints live under `/api`; carrying that on the client rather than
    # on every call keeps each test reading as the path it exercises, so moving
    # the prefix cost one line here instead of an edit per assertion.
    # `/health` is outside the prefix and is reached with a full URL.
    with TestClient(app, base_url="http://testserver/api") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="client")
def client_fixture(
    session: Session, settings: Settings, user: User
) -> Generator[TestClient, None, None]:
    """Authenticated as an ordinary user — the default for most tests."""
    yield from _build_client(session, settings, user)


@pytest.fixture(name="admin_client")
def admin_client_fixture(
    session: Session, settings: Settings, admin_user: User
) -> Generator[TestClient, None, None]:
    """Authenticated as an admin, for routes that manage shared state."""
    yield from _build_client(session, settings, admin_user)


# A password-shaped string that must never surface in a response or a log.
SMTP_PASSWORD = "smtp-secret-do-not-leak"


@pytest.fixture(name="smtp_settings")
def smtp_settings_fixture(library_dir: Path) -> Settings:
    """Settings with Kindle delivery configured."""
    return Settings(
        database_url="sqlite://",
        library_dir=library_dir,
        smtp_host="smtp.example.test",
        smtp_from="libra@example.test",
        smtp_username="libra-mailer",
        smtp_password=SMTP_PASSWORD,
    )


@pytest.fixture(name="mailbox")
def mailbox_fixture() -> list:
    """Messages the app handed to the mail server, in order."""
    return []


@pytest.fixture(name="kindle_client")
def kindle_client_fixture(
    session: Session, smtp_settings: Settings, user: User, mailbox: list
) -> Generator[TestClient, None, None]:
    """Authenticated, with delivery configured and the transport replaced.

    The mailer is injected rather than monkeypatched so the suite never opens
    a socket, and so a test can assert that nothing was sent — which is the
    half that matters for every precondition failure.
    """

    def fake_mailer():
        def send(message, settings):
            mailbox.append(message)

        return send

    yield from _build_client(
        session, smtp_settings, user, extra_overrides={get_mailer: fake_mailer}
    )


@pytest.fixture(name="anon_client")
def anon_client_fixture(session: Session, settings: Settings) -> Generator[TestClient, None, None]:
    """No auth override, so the real cookie/session path runs.

    Used both for the unauthenticated 401 sweep and for tests that log in
    for real against the seeded accounts.
    """
    yield from _build_client(session, settings, None)


@pytest.fixture(name="experiment_db")
def experiment_db_fixture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[None, None, None]:
    """A fresh database and library, as `rag load-corpus` meets them the first time."""
    monkeypatch.setenv("LIBRA_DATABASE_URL", f"sqlite:///{tmp_path / 'experiment.db'}")
    monkeypatch.setenv("LIBRA_LIBRARY_DIR", str(tmp_path / "library"))
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()
