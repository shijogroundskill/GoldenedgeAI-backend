from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pymongo.database import Database

from app.core.limiter import limiter
from app.core.security import hash_password, verify_password
from app.db import get_db
from app.models import User
from app.routers.deps import get_current_user
from app.schemas import ChangePasswordRequest, MessageResponse, UserPublic

router = APIRouter(tags=["users"])


@router.get("/me", response_model=UserPublic)
def me(current_user: User = Depends(get_current_user)):
    return UserPublic(
        id=current_user.id,
        name=current_user.name,
        username=current_user.username,
        email=current_user.email,
        email_verified=current_user.email_verified,
        subscription_start=current_user.subscription_start,
        subscription_end=current_user.subscription_end,
    )


@router.post("/me/password", response_model=MessageResponse)
@limiter.limit("10/minute")
def change_password(
    request: Request,
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    db["users"].update_one(
        {"_id": ObjectId(current_user.id)},
        {"$set": {"password_hash": hash_password(payload.new_password)}},
    )
    return MessageResponse(message="Password updated successfully.")
