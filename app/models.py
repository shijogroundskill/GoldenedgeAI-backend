from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId


@dataclass
class User:
    """Application user (backed by MongoDB `users` collection)."""

    id: str  # ObjectId hex string (JWT `sub`)
    name: str
    username: str  # normalized lowercase; optional for legacy docs without the field
    email: str
    password_hash: str
    email_verified: bool
    subscription_start: datetime | None = None
    subscription_end: datetime | None = None

    @classmethod
    def from_doc(cls, doc: dict[str, Any]) -> User:
        return cls(
            id=str(doc["_id"]),
            name=doc["name"],
            username=str(doc.get("username") or ""),
            email=doc["email"],
            password_hash=doc["password_hash"],
            email_verified=bool(doc.get("email_verified", False)),
            subscription_start=doc.get("subscription_start"),
            subscription_end=doc.get("subscription_end"),
        )


@dataclass
class Admin:
    id: str
    username: str

    @classmethod
    def from_doc(cls, doc: dict[str, Any]) -> Admin:
        return cls(
            id=str(doc["_id"]),
            username=doc["username"],
        )


def parse_object_id(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId as e:
        raise ValueError("Invalid id") from e
