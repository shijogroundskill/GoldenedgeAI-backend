"""Create the first admin from env when `admins` is empty, or optionally sync password from env."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.core.config import settings
from app.core.security import hash_password
from app.db import get_database

logger = logging.getLogger(__name__)


def ensure_default_admin() -> None:
    db = get_database()
    username = settings.admin_username.strip()
    password = (settings.admin_password or "").strip()

    if not username or not password:
        logger.warning(
            "Bootstrap admin skipped: set ADMIN_USERNAME and ADMIN_PASSWORD in .env to create or sync the admin user."
        )
        return

    if settings.admin_sync_password_on_startup:
        doc = db["admins"].find_one({"username": username})
        if doc:
            db["admins"].update_one(
                {"_id": doc["_id"]},
                {"$set": {"password_hash": hash_password(password)}},
            )
            logger.warning(
                "ADMIN_SYNC_PASSWORD_ON_STARTUP: updated password_hash for admin %r from .env. "
                "Turn this flag off after you can log in.",
                username,
            )
            return
        logger.info(
            "ADMIN_SYNC_PASSWORD_ON_STARTUP is true but no admin %r exists; falling through to create-if-empty.",
            username,
        )

    count = db["admins"].estimated_document_count()
    if count > 0:
        logger.info(
            "Bootstrap admin skipped: admins collection already has %s document(s). "
            "If login fails with the right password, delete bad rows in `admins` or set "
            "ADMIN_SYNC_PASSWORD_ON_STARTUP=true once to overwrite %r from .env.",
            count,
            username,
        )
        return

    db["admins"].insert_one(
        {
            "username": username,
            "password_hash": hash_password(password),
            "created_at": datetime.now(timezone.utc),
        }
    )
    logger.info("Created bootstrap admin username=%r", username)
