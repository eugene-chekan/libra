"""ASGI middleware: the client's real address behind a proxy, and the browser security headers."""

import ipaddress

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# HSTS: one year, as the browsers' own guidance asks for.
HSTS = "max-age=31536000"

SECURITY_HEADERS = (
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "SAMEORIGIN"),
    ("Content-Security-Policy", "frame-ancestors 'self'"),
    ("Referrer-Policy", "same-origin"),
)


class ClientAddressMiddleware:
    """Takes the client's address from a header that a trusted proxy sets.

    Behind Cloudflare that header is `CF-Connecting-IP`. Uvicorn's access log reads the same
    scope, so the log shows the real address too.
    """

    def __init__(self, app: ASGIApp, header: str) -> None:
        """Wrap `app`.

        Args:
            app: The next ASGI app.
            header: The header's name, in any case.
        """
        self.app = app
        self.header = header.lower().encode("latin-1")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket"):
            address = self._address(scope)
            if address is not None:
                port = scope["client"][1] if scope.get("client") else 0
                scope["client"] = (address, port)
        await self.app(scope, receive, send)

    def _address(self, scope: Scope) -> str | None:
        for name, value in scope["headers"]:
            if name == self.header:
                first = value.decode("latin-1").split(",")[0].strip()
                try:
                    return str(ipaddress.ip_address(first))
                except ValueError:
                    return None
        return None


class SecurityHeadersMiddleware:
    """Adds the security headers to every answer that does not set its own."""

    def __init__(self, app: ASGIApp, *, https: bool) -> None:
        """Wrap `app`.

        Args:
            app: The next ASGI app.
            https: Whether the site is served over HTTPS, which turns on HSTS.
        """
        self.app = app
        self.headers = (
            (*SECURITY_HEADERS, ("Strict-Transport-Security", HSTS)) if https else SECURITY_HEADERS
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in self.headers:
                    headers.setdefault(name, value)
            await send(message)

        await self.app(scope, receive, send_with_headers)
