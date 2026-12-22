import hashlib
import hmac
import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import CommunityComment, CommunityPost, Crop, DiseaseScan, Farm, User

logger = logging.getLogger("rythu_mitra.auth")

_DEV_FALLBACK_SECRET = "rythu-mitra-local-dev-secret-key-2026-change-in-prod"
SECRET_KEY = (os.getenv("RYTHU_SECRET_KEY") or "").strip() or _DEV_FALLBACK_SECRET
if os.getenv("VERCEL") and SECRET_KEY == _DEV_FALLBACK_SECRET:
    logger.warning("RYTHU_SECRET_KEY is not set in production; set RYTHU_SECRET_KEY in Vercel environment variables.")

ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 24 * 7


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, hex_digest = stored.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return hmac.compare_digest(dk.hex(), hex_digest)


def create_access_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "purpose": "access",
        "exp": datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRE_HOURS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_password_reset_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "purpose": "password_reset",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_password_reset_token(token: str) -> int:
    try:
        payload = jwt.decode(token.strip(), SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("purpose") != "password_reset":
            raise ValueError("Invalid token purpose")
        return int(payload["sub"])
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token",
        ) from exc


def serialize_user(user: User) -> dict:
    initials = "".join(part[0].upper() for part in user.full_name.split()[:2]) or "RM"
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "status": user.status,
        "country": user.country,
        "state": user.state,
        "district": user.district,
        "farm_size_tier": user.farm_size_tier,
        "farming_type": user.farming_type,
        "main_crops": user.main_crops or [],
        "preferred_language": user.preferred_language,
        "experience_years": user.experience_years,
        "community_points": user.community_points,
        "primary_farm_name": user.primary_farm_name,
        "soil_type": user.soil_type,
        "badges": user.badges or [],
        "member_since": user.member_since,
        "joined_label": user.joined_label,
        "onboarding_completed": user.onboarding_completed,
        "initials": initials,
    }


async def serialize_user_with_stats(user: User, db: AsyncSession) -> dict:
    data = serialize_user(user)
    area_res = await db.execute(select(func.coalesce(func.sum(Farm.area_ha), 0.0)).where(Farm.user_id == user.id))
    farms_res = await db.execute(select(func.count(Farm.id)).where(Farm.user_id == user.id))
    crops_res = await db.execute(select(func.count(Crop.id)).where(Crop.user_id == user.id))
    posts_res = await db.execute(select(func.count(CommunityPost.id)).where(CommunityPost.user_id == user.id))
    comments_res = await db.execute(select(func.count(CommunityComment.id)).where(CommunityComment.user_id == user.id))
    scans_res = await db.execute(select(func.count(DiseaseScan.id)).where(DiseaseScan.user_id == user.id))
    data["stats"] = {
        "total_farm_area_ha": round(float(area_res.scalar() or 0.0), 1),
        "farms_count": int(farms_res.scalar() or 0),
        "crops_count": int(crops_res.scalar() or 0),
        "posts_count": int(posts_res.scalar() or 0),
        "comments_count": int(comments_res.scalar() or 0),
        "scans_count": int(scans_res.scalar() or 0),
    }
    return data


async def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if (current_user.role or "").lower() not in ("admin", "administrator"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required",
        )
    return current_user
