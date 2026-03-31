from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.core.limiter import limiter
from app.core.security import create_access_token, hash_password, verify_password
from app.db import get_db
from app.models import Admin
from app.routers.deps import get_current_admin
from app.schemas import AdminCreateUserRequest, AdminLoginRequest, AdminUserRow, MessageResponse, TokenResponse

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/login", response_model=TokenResponse)
@limiter.limit("30/minute")
def admin_login(request: Request, payload: AdminLoginRequest, db: Database = Depends(get_db)):
    doc = db["admins"].find_one({"username": payload.username.strip()})
    if not doc or not verify_password(payload.password, doc["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    token = create_access_token(str(doc["_id"]), role="admin")
    return TokenResponse(access_token=token)


@router.get("/users", response_model=list[AdminUserRow])
def admin_list_users(_admin: Admin = Depends(get_current_admin), db: Database = Depends(get_db)):
    out: list[AdminUserRow] = []
    for doc in db["users"].find({}, {"password_hash": 0}).sort("created_at", -1):
        out.append(
            AdminUserRow(
                id=str(doc["_id"]),
                name=doc["name"],
                username=str(doc.get("username") or ""),
                email=doc["email"],
                email_verified=bool(doc.get("email_verified", False)),
                subscription_start=doc.get("subscription_start"),
                subscription_end=doc.get("subscription_end"),
            )
        )
    return out


@router.post("/users", response_model=AdminUserRow)
@limiter.limit("30/minute")
def admin_create_user(
    request: Request,
    payload: AdminCreateUserRequest,
    _admin: Admin = Depends(get_current_admin),
    db: Database = Depends(get_db),
):
    email_lower = str(payload.email).lower()
    username_lower = str(payload.username).strip().lower()
    if db["users"].find_one({"email": email_lower}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    if db["users"].find_one({"username": username_lower}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken")

    now = datetime.now(timezone.utc)
    doc = {
        "name": payload.name.strip(),
        "username": username_lower,
        "email": email_lower,
        "password_hash": hash_password(payload.password),
        "email_verified": True,
        "subscription_start": payload.subscription_start,
        "subscription_end": payload.subscription_end,
        "created_at": now,
    }
    try:
        result = db["users"].insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username already registered",
        )

    created = db["users"].find_one({"_id": result.inserted_id}, {"password_hash": 0})
    assert created is not None
    return AdminUserRow(
        id=str(created["_id"]),
        name=created["name"],
        username=str(created.get("username") or ""),
        email=created["email"],
        email_verified=bool(created.get("email_verified", False)),
        subscription_start=created.get("subscription_start"),
        subscription_end=created.get("subscription_end"),
    )


@router.delete("/users/{user_id}", response_model=MessageResponse)
def admin_delete_user(
    user_id: str,
    _admin: Admin = Depends(get_current_admin),
    db: Database = Depends(get_db),
):
    try:
        oid = ObjectId(user_id)
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user id")

    res = db["users"].delete_one({"_id": oid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    db["auth_tokens"].delete_many({"user_id": oid})
    return MessageResponse(message="User deleted")
