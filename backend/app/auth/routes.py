"""
MedFed Auth Routes
POST /api/auth/login
POST /api/auth/register
GET  /api/auth/me
"""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.auth.dependencies import get_current_user
from app.auth.jwt import create_access_token
from app.auth.security import hash_password, verify_password
from app.database import get_db
from app.schemas.auth import Token, UserCreate, UserOut
from app.security.audit_logger import log_event

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
async def register(user_data: UserCreate):
    db = get_db()
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user_id = str(uuid.uuid4())
    user_doc = {
        "user_id": user_id,
        "email": user_data.email,
        "password_hash": hash_password(user_data.password),
        "full_name": user_data.full_name,
        "role": user_data.role.value,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "is_active": True,
    }
    await db.users.insert_one(user_doc)
    await log_event("user_registered", user_id=user_id, user_email=user_data.email, role=user_data.role.value)

    return UserOut(
        user_id=user_id,
        email=user_data.email,
        full_name=user_data.full_name,
        role=user_data.role.value,
        created_at=user_doc["created_at"],
    )


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    db = get_db()
    user = await db.users.find_one({"email": form_data.username})
    if not user or not verify_password(form_data.password, user["password_hash"]):
        await log_event("login_failed", user_email=form_data.username, status="failed")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    token = create_access_token({"sub": user["user_id"], "role": user["role"]})
    await log_event("user_login", user_id=user["user_id"], user_email=user["email"], role=user["role"])
    return Token(
        access_token=token,
        user_id=user["user_id"],
        email=user["email"],
        role=user["role"],
        full_name=user["full_name"],
    )


@router.get("/me", response_model=UserOut)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserOut(**{k: current_user[k] for k in UserOut.model_fields if k in current_user})
