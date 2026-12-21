"""ASGI middleware: the client's real address behind a proxy, and the browser security headers."""

import hmac
import ipaddress

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# HSTS: one year, as the browsers' own guidance asks for.
HSTS = "max-age=31536000"

SECURITY_HEADERS = (
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "SAMEORIGIN"),
    ("Content-Security-Policy", "frame-ancestors 'self'"),
    ("Referrer-Policy", "same-origin"),
)


# The header a proxy proves itself with, and what a request without the right value is told.
PROXY_SECRET_HEADER = "X-Libra-Proxy-Secret"
NOT_THROUGH_PROXY = "This server only answers requests that come through its proxy."


class TrustedProxyMiddleware:
    """Checks that a request came through the trusted proxy, and takes the client's address from it.

    Behind Cloudflare the address header is `CF-Connecting-IP`. Uvicorn's access log reads the
    same scope, so the log shows the real address too.
    """

    def __init__(
        self, app: ASGIApp, *, address_header: str | None, secret: str | None, open_path: str
    ) -> None:
        """Wrap `app`.

        Args:
            app: The next ASGI app.
            address_header: The header the proxy puts the client's address in, in any case.
                Empty leaves the address as it is.
            secret: What the proxy sends in `PROXY_SECRET_HEADER`. Empty trusts every request.
            open_path: The one path served without the secret, for the host's health check.
        """
        self.app = app
        self.address_header = address_header
        self.secret = secret.encode() if secret else None
        self.open_path = open_path

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket"):
            headers = Headers(scope=scope)
            trusted = self._came_through_proxy(headers)
            if not trusted and scope["path"] != self.open_path:
                refusal = JSONResponse({"detail": NOT_THROUGH_PROXY}, status_code=403)
                await refusal(scope, receive, send)
                return
            address = self._address(headers) if trusted else None
            if address is not None:
                port = scope["client"][1] if scope.get("client") else 0
                scope["client"] = (address, port)
        await self.app(scope, receive, send)

    def _came_through_proxy(self, headers: Headers) -> bool:
        if self.secret is None:
            return True
        sent = headers.get(PROXY_SECRET_HEADER, "").encode("latin-1")
        return hmac.compare_digest(sent, self.secret)

    def _address(self, headers: Headers) -> str | None:
        if not self.address_header:
            return None
        first = headers.get(self.address_header, "").split(",")[0].strip()
        try:
            return str(ipaddress.ip_address(first))
        except ValueError:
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
