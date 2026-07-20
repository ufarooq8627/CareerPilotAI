from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from api.v1 import db_check, jobs, resumes
from common.config.settings import settings
from common.logging.logger import configure_logging, get_logger
from domains.resume.exceptions import (
    ExtractionError,
    FileNotFoundOnDiskError,
    ResumeError,
    ResumeNotFoundError,
    UnsupportedFormatError,
)
from integrations.remoteok.exceptions import (
    RemoteOKAPIError,
    RemoteOKError,
    RemoteOKParseError,
    RemoteOKRateLimit,
    RemoteOKTimeout,
    RemoteOKUnavailable,
)


configure_logging()
logger = get_logger("app")


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="An AI-powered career platform",
    debug=settings.debug,
)

app.include_router(jobs.router, prefix="/api/v1")
app.include_router(db_check.router, prefix="/api/v1")
app.include_router(resumes.router, prefix="/api/v1")


@app.exception_handler(RemoteOKError)
async def remoteok_error_handler(
    request: Request,
    error: RemoteOKError,
) -> JSONResponse:
    """Map RemoteOK infrastructure failures to stable API responses."""
    if isinstance(error, RemoteOKRateLimit):
        status_code = 429
        detail = "The job source is temporarily rate limited. Try again later."
    elif isinstance(error, (RemoteOKTimeout, RemoteOKUnavailable)):
        status_code = 503
        detail = "The job source is temporarily unavailable. Try again later."
    elif isinstance(error, (RemoteOKAPIError, RemoteOKParseError)):
        status_code = 502
        detail = "The job source returned an invalid response."
    else:
        status_code = 502
        detail = "The job source could not complete the request."

    logger.warning(
        "remoteok_error_response",
        extra={
            "path": request.url.path,
            "status_code": status_code,
            "error_type": type(error).__name__,
        },
    )
    return JSONResponse(status_code=status_code, content={"detail": detail})


@app.exception_handler(ResumeError)
async def resume_error_handler(
    request: Request,
    error: ResumeError,
) -> JSONResponse:
    """Map resume-domain errors to stable HTTP responses."""
    if isinstance(error, UnsupportedFormatError):
        status_code = 400
    elif isinstance(error, (ResumeNotFoundError, FileNotFoundOnDiskError)):
        status_code = 404
    elif isinstance(error, ExtractionError):
        status_code = 422
    else:
        status_code = 500

    logger.warning(
        "resume_error_response",
        extra={
            "path": request.url.path,
            "status_code": status_code,
            "error_type": type(error).__name__,
        },
    )
    return JSONResponse(status_code=status_code, content={"detail": str(error)})


@app.get("/", tags=["System"])
async def read_root() -> dict[str, str]:
    return {"status": "CareerPilot API Running"}


@app.get("/health", tags=["System"])
async def health_check() -> dict[str, str]:
    return {"status": "healthy", "service": settings.app_name}
