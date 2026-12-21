"""Sign-in limits, the client's real address, security headers, and what the app keeps private."""

from collections.abc import Generator, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session
from starlette.requests import Request
from starlette.responses import PlainTextResponse
from starlette.types import Receive, Scope, Send

from app.config import get_settings
from app.db import get_session
from app.http_security import NOT_THROUGH_PROXY, PROXY_SECRET_HEADER, TrustedProxyMiddleware
from app.login_throttle import (
    MAX_FAILURES_PER_ADDRESS,
    MAX_FAILURES_PER_USERNAME,
    WINDOW_SECONDS,
    LoginThrottle,
)
from app.main import ROBOTS_TXT, create_app
from app.models import User
from app.routers.health import HEALTH_PATH
from tests.conftest import USER_PASSWORD


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture(name="clock")
def clock_fixture() -> FakeClock:
    return FakeClock()


@pytest.fixture(name="throttle")
def throttle_fixture(clock: FakeClock) -> LoginThrottle:
    return LoginThrottle(clock=clock)


def test_an_address_is_stopped_after_too_many_failures(throttle: LoginThrottle) -> None:
    for i in range(MAX_FAILURES_PER_ADDRESS):
        assert throttle.retry_after("1.2.3.4", f"name{i}") is None
        throttle.record_failure("1.2.3.4", f"name{i}")

    assert throttle.retry_after("1.2.3.4", "someone-new") == WINDOW_SECONDS
    assert throttle.retry_after("5.6.7.8", "someone-new") is None


def test_a_username_is_stopped_after_failures_from_many_addresses(throttle: LoginThrottle) -> None:
    for i in range(MAX_FAILURES_PER_USERNAME):
        throttle.record_failure(f"10.0.0.{i}", "admin")

    assert throttle.retry_after("10.0.1.1", "Admin") == WINDOW_SECONDS
    assert throttle.retry_after("10.0.1.1", "someone-else") is None


def test_the_limit_lifts_when_the_oldest_failure_is_old_enough(
    throttle: LoginThrottle, clock: FakeClock
) -> None:
    for _ in range(MAX_FAILURES_PER_ADDRESS):
        throttle.record_failure("1.2.3.4", "admin")
        clock.now += 1

    assert throttle.retry_after("1.2.3.4", "admin") == WINDOW_SECONDS - MAX_FAILURES_PER_ADDRESS
    clock.now += WINDOW_SECONDS - MAX_FAILURES_PER_ADDRESS
    assert throttle.retry_after("1.2.3.4", "admin") is None


def test_a_successful_sign_in_clears_the_username_but_not_the_address(
    throttle: LoginThrottle,
) -> None:
    for i in range(MAX_FAILURES_PER_USERNAME):
        throttle.record_failure(f"10.0.0.{i % 2}", "admin")
    throttle.record_success("admin")

    assert throttle.retry_after("10.0.9.9", "admin") is None
    assert throttle.retry_after("10.0.0.1", "admin") is not None


def _login(client: TestClient, password: str, **headers: str):
    return client.post(
        "/api/auth/login", json={"username": "reader", "password": password}, headers=headers
    )


@pytest.fixture(name="make_client")
def make_client_fixture(session: Session, monkeypatch: pytest.MonkeyPatch) -> Iterator:
    """Builds the app with extra `LIBRA_` variables, read when the app is created."""
    clients: list[TestClient] = []

    def make(**env: str) -> TestClient:
        for name, value in env.items():
            monkeypatch.setenv(f"LIBRA_{name}", value)
        get_settings.cache_clear()
        app = create_app()

        def get_session_override() -> Generator[Session, None, None]:
            yield session

        app.dependency_overrides[get_session] = get_session_override
        client = TestClient(app)
        clients.append(client)
        return client

    yield make
    get_settings.cache_clear()


def test_too_many_failed_sign_ins_are_refused_even_with_the_right_password(
    make_client, user: User
) -> None:
    client = make_client()
    for _ in range(MAX_FAILURES_PER_ADDRESS):
        assert _login(client, "wrong").status_code == 401

    response = _login(client, USER_PASSWORD)

    assert response.status_code == 429
    assert response.headers["retry-after"] == str(WINDOW_SECONDS)
    assert response.json()["detail"] == "Too many failed sign-ins. Try again in 15 minutes."
    assert "set-cookie" not in response.headers


def test_the_client_address_comes_from_the_configured_header(make_client, user: User) -> None:
    client = make_client(CLIENT_IP_HEADER="CF-Connecting-IP")
    for _ in range(MAX_FAILURES_PER_ADDRESS):
        _login(client, "wrong", **{"CF-Connecting-IP": "203.0.113.7"})

    assert _login(client, "wrong", **{"CF-Connecting-IP": "203.0.113.7"}).status_code == 429
    assert _login(client, USER_PASSWORD, **{"CF-Connecting-IP": "198.51.100.2"}).status_code == 200


@pytest.mark.parametrize(
    ("env", "values"),
    [
        ({}, [f"203.0.113.{i}" for i in range(MAX_FAILURES_PER_ADDRESS + 1)]),
        (
            {"CLIENT_IP_HEADER": "CF-Connecting-IP"},
            [f"not-an-address-{i}" for i in range(MAX_FAILURES_PER_ADDRESS + 1)],
        ),
    ],
    ids=["header not configured", "not an address"],
)
def test_the_header_is_ignored_unless_configured_and_valid(
    make_client, user: User, env: dict, values: list[str]
) -> None:
    """Every attempt then counts against the one real peer, so the limit is reached."""
    client = make_client(**env)
    *failures, last = values
    for value in failures:
        _login(client, "wrong", **{"CF-Connecting-IP": value})

    assert _login(client, USER_PASSWORD, **{"CF-Connecting-IP": last}).status_code == 429


PROXY_SECRET = "the-right-secret"
THROUGH_PROXY = {PROXY_SECRET_HEADER: PROXY_SECRET}


@pytest.mark.parametrize("path", ["/", "/robots.txt", "/api/books", f"{HEALTH_PATH}/more"])
@pytest.mark.parametrize(
    "headers", [{}, {PROXY_SECRET_HEADER: "a-wrong-secret"}], ids=["no secret", "wrong secret"]
)
def test_a_request_that_skipped_the_proxy_is_refused(
    make_client, path: str, headers: dict[str, str]
) -> None:
    response = make_client(PROXY_SECRET=PROXY_SECRET).get(path, headers=headers)

    assert response.status_code == 403
    assert response.json() == {"detail": NOT_THROUGH_PROXY}
    assert response.headers["x-content-type-options"] == "nosniff"


def test_a_request_through_the_proxy_is_served(make_client, user: User) -> None:
    client = make_client(PROXY_SECRET=PROXY_SECRET)

    assert _login(client, USER_PASSWORD, **THROUGH_PROXY).status_code == 200


def test_the_health_check_needs_no_proxy_secret(make_client) -> None:
    assert make_client(PROXY_SECRET=PROXY_SECRET).get(HEALTH_PATH).status_code == 200


@pytest.mark.parametrize("env", [{}, {"PROXY_SECRET": ""}], ids=["not set", "empty"])
def test_no_proxy_secret_means_no_check(make_client, env: dict[str, str]) -> None:
    response = make_client(**env).get("/robots.txt", headers=THROUGH_PROXY)

    assert response.status_code == 200


@pytest.mark.parametrize(
    ("headers", "expected"),
    [({}, "testclient"), (THROUGH_PROXY, "203.0.113.7")],
    ids=["skipped the proxy", "through the proxy"],
)
def test_the_address_header_is_believed_only_with_the_secret(
    headers: dict[str, str], expected: str
) -> None:
    """On the health check's path, the one path that answers without the secret."""

    async def show_address(scope: Scope, receive: Receive, send: Send) -> None:
        await PlainTextResponse(Request(scope).client.host)(scope, receive, send)

    app = TrustedProxyMiddleware(
        show_address,
        address_header="CF-Connecting-IP",
        secret=PROXY_SECRET,
        open_path=HEALTH_PATH,
    )
    response = TestClient(app).get(
        HEALTH_PATH, headers={"CF-Connecting-IP": "203.0.113.7", **headers}
    )

    assert response.text == expected


def test_every_answer_carries_the_security_headers(make_client) -> None:
    client = make_client()

    for response in (client.get("/health"), client.get("/api/books")):
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "SAMEORIGIN"
        assert response.headers["content-security-policy"] == "frame-ancestors 'self'"
        assert response.headers["referrer-policy"] == "same-origin"
        assert "strict-transport-security" not in response.headers


def test_https_turns_on_strict_transport_security(make_client) -> None:
    client = make_client(SESSION_COOKIE_SECURE="true")

    assert client.get("/health").headers["strict-transport-security"] == "max-age=31536000"


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_the_api_docs_are_off_unless_asked_for(make_client, path: str) -> None:
    assert make_client().get(path).status_code == 404
    assert make_client(API_DOCS="true").get(path).status_code == 200


def test_robots_txt_asks_crawlers_to_stay_out(make_client) -> None:
    response = make_client().get("/robots.txt")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == ROBOTS_TXT
    assert "Disallow: /" in ROBOTS_TXT
