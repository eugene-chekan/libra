"""Limits failed sign-ins, so a password cannot be guessed by trying many."""

import math
import time
from collections import deque
from collections.abc import Callable, Iterator

from fastapi import HTTPException, Request

from app.auth import normalise_username
from app.logging_config import get_logger

log = get_logger(__name__)

WINDOW_SECONDS = 15 * 60
# One address reaches its limit first. The username limit is for guesses spread over many
# addresses; it is higher, so one guesser alone cannot lock a reader out.
MAX_FAILURES_PER_ADDRESS = 10
MAX_FAILURES_PER_USERNAME = 20


class LoginThrottle:
    """Counts failed sign-ins per client address and per username, in memory.

    The app runs as one process, so one count is enough. A restart clears it.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        """Start with no failures.

        Args:
            clock: Seconds that only go forward; tests pass a fake one.
        """
        self._clock = clock
        self._failures: dict[str, deque[float]] = {}

    def retry_after(self, address: str, username: str) -> int | None:
        """Seconds until a sign-in is allowed again, or None when it is allowed now.

        Args:
            address: The client's address.
            username: As typed.
        """
        now = self._clock()
        wait = max(self._wait(key, limit, now) for key, limit in _keys(address, username))
        return math.ceil(wait) if wait > 0 else None

    def record_failure(self, address: str, username: str) -> None:
        """Count a failed sign-in against both the address and the username.

        Args:
            address: The client's address.
            username: As typed.
        """
        now = self._clock()
        self._forget_before(now - WINDOW_SECONDS)
        for key, limit in _keys(address, username):
            self._failures.setdefault(key, deque(maxlen=limit)).append(now)

    def record_success(self, username: str) -> None:
        """Clear the username's failures. The address keeps its own.

        Args:
            username: As typed.
        """
        self._failures.pop(_username_key(username), None)

    def _wait(self, key: str, limit: int, now: float) -> float:
        recent = [t for t in self._failures.get(key, ()) if t > now - WINDOW_SECONDS]
        if len(recent) < limit:
            return 0
        return recent[-limit] + WINDOW_SECONDS - now

    def _forget_before(self, cutoff: float) -> None:
        stale = [key for key, times in self._failures.items() if times[-1] <= cutoff]
        for key in stale:
            del self._failures[key]


class PasswordAttempt:
    """One request's try at a password, counted against its address and its username."""

    def __init__(self, request: Request, username: str) -> None:
        """Refuse the try when there were too many failures.

        Args:
            request: The request that carries the password.
            username: As typed.

        Raises:
            HTTPException: 429, with how long to wait.
        """
        self._throttle: LoginThrottle = request.app.state.login_throttle
        self._address = request.client.host if request.client else "unknown"
        self._username = username
        wait = self._throttle.retry_after(self._address, username)
        if wait is None:
            return
        log.warning(
            "Sign-in refused for %r from %s: too many failed attempts",
            normalise_username(username),
            self._address,
            extra={"event": "sign_in_throttled", "client": self._address},
        )
        minutes = math.ceil(wait / 60)
        unit = "minute" if minutes == 1 else "minutes"
        raise HTTPException(
            status_code=429,
            detail=f"Too many failed sign-ins. Try again in {minutes} {unit}.",
            headers={"Retry-After": str(wait)},
        )

    def failed(self) -> None:
        """Count a wrong password."""
        self._throttle.record_failure(self._address, self._username)

    def succeeded(self) -> None:
        """Clear the username's failures."""
        self._throttle.record_success(self._username)


def _keys(address: str, username: str) -> Iterator[tuple[str, int]]:
    yield f"address:{address}", MAX_FAILURES_PER_ADDRESS
    yield _username_key(username), MAX_FAILURES_PER_USERNAME


def _username_key(username: str) -> str:
    return f"username:{normalise_username(username)}"
