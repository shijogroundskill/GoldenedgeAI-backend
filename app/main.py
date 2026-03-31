from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.admin_bootstrap import ensure_default_admin
from app.core.config import settings
from app.core.limiter import limiter
from app.db import ensure_indexes
from app.routers import admin, auth, users


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_indexes()
    ensure_default_admin()
    yield


app = FastAPI(
    title="GoldenedgeAI API",
    version="0.3.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS: production uses explicit origins; dev allows localhost / 127.0.0.1 with any port (Flutter web).
_origins = settings.cors_origin_list()
if _origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
elif settings.environment.lower() == "development":
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    raise RuntimeError(
        "Set CORS_ORIGINS (comma-separated HTTPS origins) when ENVIRONMENT=production"
    )


@app.get("/health")
def health():
    return {"ok": True}


app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(users.router)
