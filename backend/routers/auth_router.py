from datetime import datetime, timezone
from email.message import EmailMessage
import os
import re
import smtplib

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import (
    create_access_token,
    create_password_reset_token,
    get_current_user,
    hash_password,
    serialize_user_with_stats,
    verify_password,
    verify_password_reset_token,
)
from database import get_db
from models import AiConversation, AiMessage, CountryConfig, Farm, Notification, User
from schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    OnboardingRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
)

router = APIRouter(prefix="/api/v1", tags=["auth-and-config"])


@router.get("/config/country/{iso_code}")
async def get_country_config(iso_code: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CountryConfig).where(CountryConfig.iso_code == iso_code.upper()))
    cfg = result.scalar_one_or_none()
    if not cfg:
        raise HTTPException(status_code=404, detail="Country configuration not found")
    return {
        "iso_code": cfg.iso_code,
        "name": cfg.name,
        "default_language": cfg.default_language,
        "supported_languages": cfg.supported_languages,
        "currency_code": cfg.currency_code,
        "currency_symbol": cfg.currency_symbol,
        "measurement_system": cfg.measurement_system,
        "land_units": cfg.land_units,
        "weight_units": cfg.weight_units,
        "temperature_unit": cfg.temperature_unit,
        "date_format": cfg.date_format,
        "time_zone": cfg.time_zone,
        "weather_provider": cfg.weather_provider,
        "market_provider": cfg.market_provider,
        "government_provider": cfg.government_provider,
        "soil_provider": cfg.soil_provider,
        "ai_provider": cfg.ai_provider,
        "language_provider": cfg.language_provider,
    }


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    now = datetime.now(timezone.utc)
    user = User(
        full_name=payload.full_name.strip() or "Farmer",
        email=email,
        phone=payload.phone.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role or "Farmer",
        status="Active",
        country=payload.country or "India",
        state="",
        district="",
        farm_size_tier="",
        farming_type="",
        main_crops=[],
        preferred_language="English",
        experience_years=0,
        community_points=0,
        primary_farm_name="",
        soil_type="",
        onboarding_completed=False,
        badges=[],
        member_since=now.strftime("%B %Y"),
        joined_label=now.strftime("%d %b %Y"),
    )
    db.add(user)
    await db.flush()

    first_name = user.full_name.split()[0]
    conv = AiConversation(
        user_id=user.id,
        title="Farm advisory",
        bucket="TODAY",
        language="English",
    )
    db.add(conv)
    await db.flush()
    db.add(
        AiMessage(
            conversation_id=conv.id,
            role="assistant",
            content=f"Welcome, {first_name}. Ask me anything about your crops, weather, soil, or markets.",
        )
    )

    db.add(
        Notification(
            user_id=user.id,
            title="Welcome to Rythu Mitra",
            category="System",
            message="Complete your farm profile onboarding to unlock tailored weather and crop guidance.",
            priority="normal",
            time_label="Just now",
            is_read=False,
        )
    )
    await db.commit()
    await db.refresh(user)

    token = create_access_token(user)
    return {"access_token": token, "token_type": "bearer", "user": await serialize_user_with_stats(user, db)}


@router.post("/auth/login")
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    email = payload.email.strip().lower()
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(user)
    return {"access_token": token, "token_type": "bearer", "user": await serialize_user_with_stats(user, db)}


def _normalize_phone(val: str) -> str:
    digits = re.sub(r"\D+", "", val or "")
    return digits[-10:] if len(digits) > 10 else digits


def _send_reset_email(to_email: str, token: str) -> bool:
    host = (os.getenv("SMTP_HOST") or "").strip()
    if not host:
        return False
    port = int((os.getenv("SMTP_PORT") or "587").strip())
    user = (os.getenv("SMTP_USER") or "").strip()
    password = (os.getenv("SMTP_PASSWORD") or "").strip()
    sender = (os.getenv("SMTP_FROM") or user or "no-reply@rythumitra.ag").strip()

    msg = EmailMessage()
    msg["Subject"] = "Rythu Mitra — Password Reset Code"
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(
        f"Use the following password reset code within 15 minutes:\n\n{token}\n\n"
        "If you did not request a password reset, you can ignore this email."
    )
    with smtplib.SMTP(host, port, timeout=10) as smtp:
        smtp.starttls()
        if user and password:
            smtp.login(user, password)
        smtp.send_message(msg)
    return True


@router.post("/auth/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    email = payload.email.strip().lower()
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    smtp_configured = bool((os.getenv("SMTP_HOST") or "").strip())
    if smtp_configured:
        if user:
            token = create_password_reset_token(user)
            try:
                _send_reset_email(user.email, token)
            except Exception as exc:
                raise HTTPException(status_code=500, detail="Unable to send reset email") from exc
        return {
            "sent": True,
            "mode": "email",
            "message": "If an account exists for that email, a password reset code has been sent.",
        }

    if not payload.phone.strip():
        raise HTTPException(
            status_code=400,
            detail="Enter the phone number linked to your account to verify your identity.",
        )

    if not user or not user.phone:
        raise HTTPException(
            status_code=400,
            detail="We could not verify that email and phone number combination.",
        )

    if _normalize_phone(user.phone) != _normalize_phone(payload.phone):
        raise HTTPException(
            status_code=400,
            detail="We could not verify that email and phone number combination.",
        )

    return {
        "verified": True,
        "mode": "direct",
        "reset_token": create_password_reset_token(user),
        "message": "Identity verified. Enter your new password below.",
    }


@router.post("/auth/reset-password")
async def reset_password(payload: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    if len(payload.new_password or "") < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")

    user_id = verify_password_reset_token(payload.reset_token)
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Account not found")

    user.password_hash = hash_password(payload.new_password)
    await db.commit()
    return {"reset": True, "message": "Password updated successfully. You can now sign in."}


@router.get("/auth/me")
async def get_me(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return {"user": await serialize_user_with_stats(current_user, db)}


@router.put("/auth/onboarding")
async def save_onboarding(
    payload: OnboardingRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()
    if payload.country:
        current_user.country = payload.country
    if payload.state:
        current_user.state = payload.state
    if payload.district:
        current_user.district = payload.district
    if payload.farm_size_tier:
        current_user.farm_size_tier = payload.farm_size_tier
    if payload.farming_type:
        current_user.farming_type = payload.farming_type
    if payload.main_crops is not None:
        current_user.main_crops = payload.main_crops
    if payload.preferred_language:
        current_user.preferred_language = payload.preferred_language
    current_user.onboarding_completed = True

    # Ensure newly onboarded user has a starter farm if they have none yet
    farms_res = await db.execute(select(Farm).where(Farm.user_id == current_user.id))
    if not farms_res.scalars().all():
        size_map = {
            "Under 2 hectares": 1.6,
            "2–10 hectares": 6.4,
            "10–50 hectares": 14.2,
            "50+ hectares": 54.0,
        }
        area = size_map.get(current_user.farm_size_tier, 5.0)
        farm_name = current_user.primary_farm_name or f"{current_user.district or current_user.full_name.split()[0]} Farm"
        if not current_user.primary_farm_name:
            current_user.primary_farm_name = farm_name
        starter = Farm(
            user_id=current_user.id,
            name=farm_name,
            location=current_user.district or current_user.country or "Home Location",
            state=current_user.state or "",
            area_ha=area,
            farming_type=current_user.farming_type or "Mixed farming",
            active_fields=1,
            status="Active",
            progress_pct=80,
            soil_type=current_user.soil_type or "Loamy soil",
        )
        db.add(starter)

    await db.commit()
    await db.refresh(current_user)
    return {"user": await serialize_user_with_stats(current_user, db)}


@router.put("/auth/profile")
async def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(current_user, field, value)
    await db.commit()
    await db.refresh(current_user)
    return {"user": await serialize_user_with_stats(current_user, db)}
