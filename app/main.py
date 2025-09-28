from contextlib import asynccontextmanager

import logfire
import redis.asyncio as redis
from anyio import to_thread
from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import ORJSONResponse
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter
from secure import Secure
from sqlalchemy.orm import Session
from app.models import user, task, event

from app.routers import auth, tasks, events

from app.common.dependencies import get_session
from app.common.exceptions import (
    BadGatewayError,
    CustomHTTPException,
    InternalServerError,
)
from app.core.handlers import (
    bad_gateway_error_exception_handler,
    base_exception_handler,
    custom_http_exception_handler,
    internal_server_error_exception_handler,
    request_validation_exception_handler,
)
from app.core.settings import get_settings
from app.core.tags import RouteTags
from app.sample_module.apis import router as sample_router

# Globals
tags = RouteTags()
settings = get_settings()
secure_headers = Secure.with_default_headers()
# constants

REQ_RATE = settings.REQ_RATE # Number of requests
REQ_RATE_TIME = settings.REQ_RATE_TIME # Number of seconds

# Lifespan (startup, shutdown)
@asynccontextmanager
async def lifespan(_: FastAPI):
    print("Starting Server...")

    print("Setting up rate limiter")
    redis_connection = redis.from_url(
        settings.REDIS_BROKER_URL,
        encoding="utf-8",
        decode_responses=True
    )
    await FastAPILimiter.init(redis_connection)

    yield
    print("Shutting Down Server...")


app = FastAPI(
    title="Behemoth Event Management API",
    lifespan=lifespan,
    default_response_class=ORJSONResponse,
    dependencies=[Depends(RateLimiter(times=REQ_RATE, seconds=REQ_RATE_TIME))],
    docs_url="/docs",
    redoc_url="/redoc",
    contact={
        "name": "GrandGale Technologies",
        "url": "https://github.com/GrandGaleTechnologies",
        "email": "contact@grandgale.tech",
    },
)


app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(events.router, prefix="/api/events", tags=["Events"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["Tasks"])

@app.get("/")
async def root():
    return {"message": "Event Management API", "docs": "/docs"}

# Healthcheck
@app.get("/health", include_in_schema=False)
async def health(_: Session = Depends(get_session)):
    """App Healthcheck"""
    return {"status": "Ok!"}

# Allowed Origins
origins = ["*"]

# Middlewares
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    GZipMiddleware,
    minimum_size=5000,  # Minimum size of the response before it is compressed in bytes
)

# Exception Handlers
app.add_exception_handler(Exception, base_exception_handler)
app.add_exception_handler(RequestValidationError, request_validation_exception_handler)  # type: ignore
app.add_exception_handler(InternalServerError, internal_server_error_exception_handler)  # type: ignore
app.add_exception_handler(BadGatewayError, bad_gateway_error_exception_handler)  # type: ignore
app.add_exception_handler(CustomHTTPException, custom_http_exception_handler)  # type: ignore