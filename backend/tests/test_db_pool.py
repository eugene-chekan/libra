"""The connection pool must never make a request wait for a connection."""

import threading

import anyio
import anyio.to_thread

from app.db import get_engine

# A burst of requests deadlocked when the pool held fewer connections than the
# thread pool has threads: the threads waiting for a connection kept the
# requests that held one from finishing.
WAIT_SECONDS = 5


async def _thread_limit() -> int:
    return int(anyio.to_thread.current_default_thread_limiter().total_tokens)


def test_engine_gives_every_thread_a_connection_without_waiting():
    wanted = anyio.run(_thread_limit) + 1
    opened = []
    worker = threading.Thread(
        target=lambda: opened.extend(get_engine().connect() for _ in range(wanted)),
        daemon=True,
    )
    worker.start()
    worker.join(WAIT_SECONDS)
    for connection in opened:
        connection.close()

    assert not worker.is_alive(), f"only {len(opened)} of {wanted} connections opened"
    assert len(opened) == wanted
