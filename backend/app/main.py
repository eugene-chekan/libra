import mimetypes
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.types import Scope

from app.config import get_settings
from app.db import init_db
from app.http_security import SecurityHeadersMiddleware, TrustedProxyMiddleware
from app.logging_config import configure_logging, get_logger
from app.login_throttle import LoginThrottle
from app.routers import (
    admin_settings,
    auth,
    books,
    events,
    health,
    librarian,
    maintenance,
    notes,
    shelves,
    tags,
    users,
)
from app.version import VERSION

log = get_logger(__name__)

# The sentence the client shows for any error no route handled. It says nothing about the cause,
# which stays in the log.
SERVER_FAULT = "The server ran into a problem. Try again in a moment."

# A private library has nothing for a search engine.
ROBOTS_TXT = "User-agent: *\nDisallow: /\n"

# Python's mimetypes table predates woff2 on most systems, so StaticFiles would
# guess `application/octet-stream` for every font the client ships. Browsers
# mostly sniff their way past that, which is exactly what makes it worth
# fixing: it works until something with a strict font or CSP policy declines to
# guess, and then a page renders in Times New Roman for no visible reason.
mimetypes.add_type("font/woff2", ".woff2")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


def is_client_route(path: str) -> bool:
    """Whether a path that matched no file should be answered with the app.

    Args:
        path: As `StaticFiles` gives it, which on Windows uses backslashes —
            hence the normalisation, without which the `api/` check never fires.
    """
    url_path = path.replace("\\", "/").lstrip("/")
    if url_path.startswith("api/"):
        return False
    return "." not in url_path.rsplit("/", 1)[-1]


class SpaStaticFiles(StaticFiles):
    """Serves the built client, and serves it again for client-side routes."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            if exc.status_code != 404 or not is_client_route(path):
                raise
            return await super().get_response("index.html", scope)


async def unhandled_error(request: Request, exc: Exception) -> JSONResponse:
    """Answer an error no route handled with JSON, and log it with its traceback."""
    log.error(
        "Unhandled error on %s %s",
        request.method,
        request.url.path,
        exc_info=exc,
        extra={"event": "unhandled_error", "method": request.method, "path": request.url.path},
    )
    return JSONResponse({"detail": SERVER_FAULT}, status_code=500)


def create_app() -> FastAPI:
    """Build the application: middleware, routes, and the client in front."""
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_format)

    docs = settings.api_docs
    app = FastAPI(
        title="libra",
        version=VERSION,
        lifespan=lifespan,
        docs_url="/docs" if docs else None,
        redoc_url="/redoc" if docs else None,
        openapi_url="/openapi.json" if docs else None,
    )
    app.add_exception_handler(Exception, unhandled_error)
    app.state.login_throttle = LoginThrottle()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(
        TrustedProxyMiddleware,
        address_header=settings.client_ip_header,
        secret=settings.proxy_secret,
        open_path=health.HEALTH_PATH,
    )
    # Added last, so it runs first: a refusal by the proxy check carries the headers too.
    app.add_middleware(SecurityHeadersMiddleware, https=settings.session_cookie_secure)

    @app.get("/robots.txt", include_in_schema=False)
    def robots_txt() -> PlainTextResponse:
        return PlainTextResponse(ROBOTS_TXT)

    app.include_router(health.router)

    api = APIRouter(prefix="/api")
    api.include_router(auth.router)
    api.include_router(users.router)
    api.include_router(shelves.router)
    api.include_router(tags.router)
    api.include_router(books.router)
    api.include_router(notes.router)
    api.include_router(librarian.router)
    api.include_router(maintenance.router)
    api.include_router(admin_settings.router)
    api.include_router(events.router)
    app.include_router(api)

    if settings.web_dir.is_dir():
        app.mount(
            "/",
            SpaStaticFiles(directory=settings.web_dir, html=True),
            name="web",
        )
        log.info("Serving the client from %s", settings.web_dir)
    else:
        log.info("No client build at %s; serving the API only", settings.web_dir)

    return app


app = create_app()
