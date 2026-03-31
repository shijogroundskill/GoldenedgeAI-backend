from collections.abc import Generator

import certifi
from pymongo import MongoClient
from pymongo.database import Database

from app.core.config import settings

_client: MongoClient | None = None


def _mongodb_uses_tls(url: str) -> bool:
    u = url.lower()
    return u.startswith("mongodb+srv://") or "tls=true" in u or "ssl=true" in u


def _mongo_client_kwargs() -> dict:
    """TLS to Atlas: certifi CA bundle; optional OCSP off or tlsInsecure (mutually exclusive in PyMongo)."""
    kw: dict = {"serverSelectionTimeoutMS": 5000}
    if _mongodb_uses_tls(settings.mongodb_url):
        kw["tlsCAFile"] = certifi.where()
        if settings.mongodb_tls_insecure:
            kw["tlsInsecure"] = True
        elif settings.mongodb_tls_disable_ocsp:
            kw["tlsDisableOCSPEndpointCheck"] = True
    return kw


def get_client() -> MongoClient:
    global _client
    if _client is None:
        # Fail fast if MongoDB is unreachable (default driver timeout is very long).
        _client = MongoClient(settings.mongodb_url, **_mongo_client_kwargs())
    return _client


def get_database() -> Database:
    return get_client()[settings.mongodb_db_name]


def ensure_indexes() -> None:
    """Create indexes once at startup (idempotent)."""
    db = get_database()
    db["users"].create_index("email", unique=True)
    db["users"].create_index("username", unique=True, sparse=True)
    db["auth_tokens"].create_index("token_hash")
    db["auth_tokens"].create_index([("user_id", 1), ("kind", 1)])
    db["admins"].create_index("username", unique=True)


def get_db() -> Generator[Database, None, None]:
    """FastAPI dependency: yields the application database."""
    yield get_database()
