from datetime import datetime, timedelta, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pymongo.database import Database

from app.core.config import settings
from app.core.email_sending import send_email
from app.core.limiter import limiter
from app.core.security import create_access_token, verify_password
from app.core.tokens import hash_token, new_raw_token
from app.db import get_db
from app.models import User
from app.schemas import (
    LoginRequest,
    MessageResponse,
    ResendVerificationRequest,
    TokenResponse,
    VerifyEmailRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])

TOKEN_KIND_VERIFY = "verify_email"


def _issue_token(db: Database, user_id: str, kind: str, hours: int) -> str:
    uid = ObjectId(user_id)
    db["auth_tokens"].delete_many({"user_id": uid, "kind": kind})
    raw = new_raw_token()
    th = hash_token(raw)
    exp = datetime.now(timezone.utc) + timedelta(hours=hours)
    db["auth_tokens"].insert_one(
        {
            "user_id": uid,
            "kind": kind,
            "token_hash": th,
            "expires_at": exp,
            "used_at": None,
        }
    )
    return raw


def _consume_token(db: Database, raw: str, kind: str) -> User | None:
    th = hash_token(raw)
    now = datetime.now(timezone.utc)
    row = db["auth_tokens"].find_one(
        {
            "token_hash": th,
            "kind": kind,
            "used_at": None,
            "expires_at": {"$gt": now},
        }
    )
    if not row:
        return None
    user_doc = db["users"].find_one({"_id": row["user_id"]})
    if not user_doc:
        return None
    db["auth_tokens"].update_one({"_id": row["_id"]}, {"$set": {"used_at": now}})
    return User.from_doc(user_doc)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("20/minute")
def login(request: Request, payload: LoginRequest, db: Database = Depends(get_db)):
    uname = str(payload.username).strip().lower()
    user_doc = db["users"].find_one({"username": uname})
    if not user_doc or not verify_password(payload.password, user_doc["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    user = User.from_doc(user_doc)
    if settings.email_verification_required and not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified. Check your inbox or use resend verification.",
        )

    token = create_access_token(user.id, role="user")
    return TokenResponse(access_token=token)


@router.post("/verify-email", response_model=MessageResponse)
@limiter.limit("10/minute")
def verify_email(request: Request, payload: VerifyEmailRequest, db: Database = Depends(get_db)):
    user = _consume_token(db, payload.token.strip(), TOKEN_KIND_VERIFY)
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")

    db["users"].update_one(
        {"_id": ObjectId(user.id)},
        {"$set": {"email_verified": True}},
    )
    return MessageResponse(message="Email verified")


@router.post("/resend-verification", response_model=MessageResponse)
@limiter.limit("3/minute")
def resend_verification(request: Request, payload: ResendVerificationRequest, db: Database = Depends(get_db)):
    if not settings.smtp_host.strip():
        return MessageResponse(message="If an account exists, a verification email would be sent.")

    user_doc = db["users"].find_one({"email": str(payload.email).lower()})
    if user_doc and not user_doc.get("email_verified", False):
        user = User.from_doc(user_doc)
        raw = _issue_token(db, user.id, TOKEN_KIND_VERIFY, hours=48)
        body = (
            f"Hi {user.name},\n\n"
            f"Verify your email using this token with POST /auth/verify-email:\n\n{raw}\n"
        )
        send_email(user.email, "Verify your Goldenedge AI email", body)

    return MessageResponse(message="If an account exists for this email, a verification link has been sent.")
