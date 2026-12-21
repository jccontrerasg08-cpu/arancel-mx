"""FastAPI application factory for the public read-only service."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import asynccontextmanager
import logging
from pathlib import Path
import tempfile
import threading
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from arancel_mx.api import API_VERSION
from arancel_mx.api.config import ApiSettings, load_settings
from arancel_mx.api.models import (
    ErrorDetail,
    ErrorEnvelope,
    NotReadyResponse,
    ReadyResponse,
)
from arancel_mx.api.routes import router as service_router
from arancel_mx.consumer import Dataset
from arancel_mx.consumer.http import build_session
from arancel_mx.consumer.errors import (
    DatasetError,
    DatasetUnavailableError,
    InvalidCodeError,
    QueryError,
    RecordNotFoundError,
)


logger = logging.getLogger(__name__)
DatasetLoader = Callable[[ApiSettings], Dataset]
_MARKETING_DIR = Path(__file__).with_name("static") / "site"
_MARKETING_PAGE = _MARKETING_DIR / "index.html"
_TRADE_PAGE = _MARKETING_DIR / "trade.html"
_TRADE_ANALYTICS_PAGE = _MARKETING_DIR / "trade-analytics.html"
_MARKETING_PAGES = (
    "/",
    "/features",
    "/releases",
    "/release-analytics",
    "/documentation",
    "/community",
    "/trust",
    "/records",
    "/chapters",
    "/changes",
    "/data",
    "/learn",
    "/moa",
    "/wiki",
    "/glossary",
    "/trade-context",
    "/maps",
)
# Former addresses of renamed pages; vercel.json carries the same permanent redirects.
_MOVED_PAGES = {
    "/pricing": "/releases",
    "/analytics": "/release-analytics",
    "/product": "/app",
    "/moa-guide": "/moa",
}
_API_DESCRIPTION = """
Public, read-only HTTP access to the verified `arancel-mx` dataset through the
versioned `/v1` contract.

The service is informational and is **not legal advice**. `search` and `suggest`
are retrieve-only helpers; this service **does not classify merchandise**. The API
does not expose dataset mutation, source capture, reconciliation, or publication
endpoints.
""".strip()


def _load_dataset(settings: ApiSettings) -> Dataset:
    """Resolve and verify the configured immutable dataset release."""

    return Dataset.version(
        settings.dataset_tag,
        cache_dir=settings.cache_dir,
        timeout=settings.timeout,
        offline=settings.offline,
        session=(
            build_session(github_token=settings.github_token)
            if settings.github_token
            else None
        ),
    )


def _request_id() -> str:
    """Generate one opaque server-owned identity for a single request."""

    return uuid4().hex


def _error_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    message: str,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    """Build one sanitized error envelope without exposing exception details."""

    request_id = getattr(request.state, "request_id", None) or _request_id()
    payload = ErrorEnvelope(
        error=ErrorDetail(code=code, message=message, request_id=request_id)
    )
    response = JSONResponse(
        status_code=status_code,
        content=payload.model_dump(),
        headers=dict(headers) if headers is not None else None,
    )
    response.headers["X-Request-ID"] = request_id
    return response


def create_app(
    *,
    settings: ApiSettings | None = None,
    dataset_loader: DatasetLoader | None = None,
) -> FastAPI:
    """Create an import-safe app whose dataset is loaded only during lifespan."""

    loader = dataset_loader or _load_dataset

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        application.state.dataset = None
        application.state.settings = None
        application.state.ready = False
        application.state.startup_error = None

        try:
            resolved_settings = settings if settings is not None else load_settings()
        except ValueError as exc:
            application.state.startup_error = exc.__class__.__name__
            logger.error(
                "API startup configuration failed error_type=%s",
                exc.__class__.__name__,
            )
            yield
            return

        application.state.settings = resolved_settings
        logger.info("loading verified dataset tag=%s", resolved_settings.dataset_tag)
        try:
            dataset = loader(resolved_settings)
        except DatasetError as exc:
            application.state.startup_error = exc.__class__.__name__
            logger.error(
                "dataset startup verification failed tag=%s error_type=%s",
                resolved_settings.dataset_tag,
                exc.__class__.__name__,
            )
            yield
            return
        except Exception as exc:
            application.state.startup_error = exc.__class__.__name__
            logger.error(
                "unexpected API startup failure tag=%s error_type=%s",
                resolved_settings.dataset_tag,
                exc.__class__.__name__,
            )
            raise

        logger.info(
            "verified dataset ready tag=%s dataset_version=%s schema_version=%s",
            resolved_settings.dataset_tag,
            dataset.info.dataset_version,
            dataset.info.schema_version,
        )
        application.state.dataset = dataset
        application.state.ready = True
        try:
            yield
        finally:
            application.state.ready = False

    application = FastAPI(
        title="Arancel MX API",
        description=_API_DESCRIPTION,
        version=API_VERSION,
        license_info={"name": "Apache-2.0", "identifier": "Apache-2.0"},
        lifespan=lifespan,
    )
    application.state.dataset = None
    application.state.settings = None
    application.state.ready = False
    application.state.startup_error = None

    @application.middleware("http")
    async def cors_middleware(request: Request, call_next):
        origin = request.headers.get("origin")
        configured_origins = getattr(application.state.settings, "cors_origins", ())
        allowed_origin = (
            origin if origin is not None and origin in configured_origins else None
        )
        requested_method = request.headers.get("access-control-request-method")

        if request.method == "OPTIONS" and requested_method:
            if allowed_origin is not None and requested_method == "GET":
                return Response(
                    status_code=204,
                    headers={
                        "Access-Control-Allow-Origin": allowed_origin,
                        "Access-Control-Allow-Methods": "GET, OPTIONS",
                        "Access-Control-Allow-Headers": "X-Request-ID",
                        "Access-Control-Expose-Headers": "X-Request-ID",
                        "Vary": "Origin",
                    },
                )
            return await call_next(request)

        response = await call_next(request)
        if allowed_origin is not None:
            response.headers["Access-Control-Allow-Origin"] = allowed_origin
            response.headers["Access-Control-Expose-Headers"] = "X-Request-ID"
            response.headers["Vary"] = "Origin"
        return response

    @application.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = _request_id()
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    @application.exception_handler(InvalidCodeError)
    async def invalid_code_handler(request: Request, exc: InvalidCodeError):
        return _error_response(
            request,
            status_code=400,
            code="invalid_code",
            message="Invalid tariff code.",
        )

    @application.exception_handler(RecordNotFoundError)
    async def record_not_found_handler(request: Request, exc: RecordNotFoundError):
        return _error_response(
            request,
            status_code=404,
            code="record_not_found",
            message="Tariff record not found.",
        )

    @application.exception_handler(QueryError)
    async def query_error_handler(request: Request, exc: QueryError):
        return _error_response(
            request,
            status_code=503,
            code="dataset_inconsistent",
            message="The verified dataset could not satisfy this query safely.",
        )

    @application.exception_handler(DatasetError)
    async def dataset_error_handler(request: Request, exc: DatasetError):
        return _error_response(
            request,
            status_code=503,
            code="dataset_unavailable",
            message="The verified dataset is unavailable.",
        )

    @application.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        return _error_response(
            request,
            status_code=422,
            code="validation_error",
            message="Request validation failed.",
        )

    @application.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404:
            code = "route_not_found"
            message = "Route not found."
        elif exc.status_code == 405:
            code = "method_not_allowed"
            message = "Method not allowed."
        else:
            code = "http_error"
            message = "Request failed."
        return _error_response(
            request,
            status_code=exc.status_code,
            code=code,
            message=message,
            headers=exc.headers,
        )

    @application.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", None) or _request_id()
        logger.error(
            "unhandled API exception request_id=%s error_type=%s",
            request_id,
            exc.__class__.__name__,
        )
        return _error_response(
            request,
            status_code=500,
            code="internal_error",
            message="Internal server error.",
        )

    application.include_router(service_router)
    application.mount(
        "/assets",
        StaticFiles(directory=_MARKETING_DIR / "assets"),
        name="marketing-assets",
    )

    @application.get("/favicon.svg", include_in_schema=False)
    def favicon() -> FileResponse:
        """Serve the compact canonical mark declared by the public HTML shell."""

        return FileResponse(_MARKETING_DIR / "favicon.svg", media_type="image/svg+xml")

    @application.get("/feeds/dof-changes.xml", include_in_schema=False)
    def dof_changes_feed() -> FileResponse:
        """Serve the Atom feed of DOF instruments that change the Tarifa, as Vercel does."""

        return FileResponse(_MARKETING_DIR / "feeds" / "dof-changes.xml", media_type="application/atom+xml")

    def marketing_page() -> FileResponse:
        """Serve the public product site while keeping API routes versioned."""

        return FileResponse(_MARKETING_PAGE, media_type="text/html")

    for public_path in _MARKETING_PAGES:
        application.add_api_route(public_path, marketing_page, include_in_schema=False)

    def moved_page(destination: str) -> Callable[[Request], RedirectResponse]:
        def redirect(request: Request) -> RedirectResponse:
            query = request.url.query
            return RedirectResponse(f"{destination}?{query}" if query else destination, status_code=301)

        return redirect

    for old_path, new_path in _MOVED_PAGES.items():
        application.add_api_route(old_path, moved_page(new_path), include_in_schema=False)

    @application.get("/trade", include_in_schema=False)
    def trade_desk() -> FileResponse:
        """Serve the source-cited trade orientation desk."""

        return FileResponse(_TRADE_PAGE, media_type="text/html")

    @application.get("/trade-analytics", include_in_schema=False)
    def trade_analytics() -> FileResponse:
        """Serve the transparent BCMM analytics orientation page."""

        return FileResponse(_TRADE_ANALYTICS_PAGE, media_type="text/html")

    @application.get("/app", include_in_schema=False)
    @application.get("/app/{client_path:path}", include_in_schema=False)
    def explorer(client_path: str = "") -> FileResponse:
        """Serve the React explorer and its durable client-side routes."""

        return marketing_page()

    @application.get("/changes/{client_path:path}", include_in_schema=False)
    def change_detail(client_path: str = "") -> FileResponse:
        """Serve the client-side page of one DOF publication."""

        return marketing_page()

    static_lock = threading.Lock()

    def static_root() -> Path:
        """Build the release's static data tree once, on first request."""

        with static_lock:
            root = getattr(application.state, "static_root", None)
            if root is not None:
                return root
            dataset = application.state.dataset
            if (
                not application.state.ready
                or dataset is None
                or dataset.info.path is None
            ):
                raise DatasetUnavailableError("verified dataset is not ready")
            from arancel_mx.static_api import build_static_api

            root = Path(tempfile.mkdtemp(prefix="arancel-mx-static-")) / "v1"
            build_static_api(
                Path(dataset.info.path),
                root,
                dataset_tag=application.state.settings.dataset_tag,
                release_verified=bool(dataset.info.release_verified),
            )
            application.state.static_root = root.resolve()
            return application.state.static_root

    @application.get("/data/v1/{file_path:path}", include_in_schema=False)
    def static_data(file_path: str) -> FileResponse:
        """Serve the static data API (decision 0002) for local and self-hosted use."""

        root = static_root()
        target = (root / file_path).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise StarletteHTTPException(status_code=404)
        return FileResponse(target, media_type="application/json")

    @application.get(
        "/readyz",
        response_model=ReadyResponse,
        responses={
            503: {
                "model": NotReadyResponse,
                "description": "Verified dataset is not ready.",
            }
        },
    )
    def readiness():
        dataset = application.state.dataset
        if not application.state.ready or dataset is None:
            return JSONResponse(
                NotReadyResponse(status="not_ready").model_dump(),
                status_code=503,
            )
        dataset_version = dataset.info.dataset_version
        if dataset_version is None:
            raise DatasetUnavailableError("verified dataset version is missing")
        return ReadyResponse(status="ready", dataset_version=dataset_version)

    return application


app = create_app()
