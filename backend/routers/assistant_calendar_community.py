from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from agronomy import generate_mitra_reply
from ai_agent import run_orchestrated_tools, synthesize_grounded_reply
from auth import get_current_user
from database import get_db
from gemini_ai import gemini_configured, generate_gemini_chat_reply
from live_apis import fetch_live_weather
from models import (
    AiConversation,
    AiMessage,
    CalendarActivity,
    CommunityComment,
    CommunityGroup,
    CommunityPost,
    ContactMessage,
    Crop,
    DiseaseScan,
    GovernmentScheme,
    KnowledgeArticle,
    MarketPrice,
    Notification,
    SchemeApplication,
    SoilSample,
    User,
    WeatherSnapshot,
)
from schemas import (
    ActivityCreate,
    ActivityUpdate,
    ChatMessageCreate,
    CommentCreate,
    ContactCreate,
    ConversationCreate,
    PostCreate,
)

router = APIRouter(prefix="/api/v1", tags=["assistant-calendar-community"])


# --- AI ASSISTANT ---

def serialize_conv(conv: AiConversation) -> dict:
    return {
        "id": conv.id,
        "title": conv.title,
        "bucket": conv.bucket,
        "language": conv.language,
        "messages": [
            {"id": m.id, "role": m.role, "content": m.content}
            for m in (conv.messages or [])
        ],
    }


@router.get("/assistant/tts")
async def synthesize_tts_audio(
    text: str,
    lang: str = "en",
):
    """Stream natural TTS audio (MP3) for all 7 supported languages."""
    clean_text = (text or "").strip()[:480]
    if not clean_text:
        raise HTTPException(status_code=400, detail="Text is required")

    lang_map = {
        "english": "en",
        "en": "en",
        "en-in": "en",
        "తెలుగు": "te",
        "telugu": "te",
        "te": "te",
        "te-in": "te",
        "हिन्दी": "hi",
        "hindi": "hi",
        "hi": "hi",
        "hi-in": "hi",
        "தமிழ்": "ta",
        "tamil": "ta",
        "ta": "ta",
        "ta-in": "ta",
        "ಕನ್ನಡ": "kn",
        "kannada": "kn",
        "kn": "kn",
        "kn-in": "kn",
        "मराठी": "mr",
        "marathi": "mr",
        "mr": "mr",
        "mr-in": "mr",
        "kiswahili": "sw",
        "swahili": "sw",
        "sw": "sw",
        "sw-ke": "sw",
    }
    tl = lang_map.get((lang or "en").strip().lower(), "en")

    # Split into <=180 char chunks so Google TTS always succeeds cleanly
    words = clean_text.split()
    chunks: list[str] = []
    cur = ""
    for w in words:
        if len(cur) + len(w) + 1 <= 180:
            cur = f"{cur} {w}".strip()
        else:
            if cur:
                chunks.append(cur)
            cur = w[:180]
    if cur:
        chunks.append(cur)

    audio_parts: list[bytes] = []
    try:
        async with httpx.AsyncClient(
            timeout=10.0,
            headers={"User-Agent": "Mozilla/5.0"},
        ) as client:
            for chunk in chunks[:4]:
                r = await client.get(
                    "https://translate.google.com/translate_tts",
                    params={
                        "ie": "UTF-8",
                        "client": "tw-ob",
                        "tl": tl,
                        "q": chunk,
                    },
                )
                if r.status_code == 200 and r.content:
                    audio_parts.append(r.content)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"TTS service unavailable: {exc}")

    if not audio_parts:
        raise HTTPException(status_code=502, detail="Could not synthesize audio for selected language")

    return Response(
        content=b"".join(audio_parts),
        media_type="audio/mpeg",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/assistant/conversations")
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AiConversation)
        .options(selectinload(AiConversation.messages))
        .where(AiConversation.user_id == current_user.id)
        .order_by(AiConversation.id)
    )
    return {
        "conversations": [serialize_conv(c) for c in res.scalars().all()],
        "ai_provider": "Gemini AI" if gemini_configured() else "Agronomy Fallback",
    }


@router.post("/assistant/conversations", status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    first_name = current_user.full_name.split()[0]
    conv = AiConversation(
        user_id=current_user.id,
        title=payload.title.strip() or "New farm advisory",
        bucket="TODAY",
        language=payload.language,
    )
    db.add(conv)
    await db.flush()
    welcome_map = {
        "తెలుగు": f"నమస్కారం {first_name}. ఈరోజు మీ పొలం, వాతావరణం, మార్కెట్ ధరలు, పంట వ్యాధులు లేదా ప్రభుత్వ పథకాల గురించి ఏదైనా అడగండి.",
        "हिन्दी": f"नमस्ते {first_name}। आज अपने खेत, मौसम, मंडी भाव, फसल रोग या सरकारी योजनाओं के बारे में कुछ भी पूछें।",
        "தமிழ்": f"வணக்கம் {first_name}. இன்று உங்கள் பண்ணை, வானிலை, சந்தை விலை அல்லது அரசு திட்டங்கள் பற்றி கேளுங்கள்.",
        "ಕನ್ನಡ": f"ನಮಸ್ಕಾರ {first_name}. ಇಂದು ನಿಮ್ಮ ಕೃಷಿಭೂಮಿ, ಹವಾಮಾನ, ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ಅಥವಾ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳ ಬಗ್ಗೆ ಕೇಳಿ.",
        "मराठी": f"नमस्कार {first_name}. आज तुमचे शेत, हवामान, बाजार भाव किंवा सरकारी योजनांबद्दल काहीही विचारा.",
        "Kiswahili": f"Habari {first_name}. Uliza chochote kuhusu shamba lako, hali ya hewa, bei za soko au mipango ya serikali leo.",
    }
    welcome_text = welcome_map.get(
        payload.language,
        f"Good morning, {first_name}. How can I help with your farm today?",
    )
    welcome = AiMessage(
        conversation_id=conv.id,
        role="assistant",
        content=welcome_text,
    )
    db.add(welcome)
    await db.commit()

    res = await db.execute(
        select(AiConversation)
        .options(selectinload(AiConversation.messages))
        .where(AiConversation.id == conv.id)
    )
    return {
        "conversation": serialize_conv(res.scalar_one()),
        "ai_provider": "Gemini AI" if gemini_configured() else "Agronomy Fallback",
    }


async def _run_farmer_chat_turn(
    conv: AiConversation,
    prompt_text: str,
    reply_lang: str,
    current_user: User,
    db: AsyncSession,
    image_bytes: Optional[bytes] = None,
    mime_type: str = "image/jpeg",
    image_label: str = "",
) -> dict:
    prior_messages = list(conv.messages or [])
    display_content = f"📷 [{image_label}] {prompt_text}".strip() if image_label else prompt_text
    user_msg = AiMessage(conversation_id=conv.id, role="user", content=display_content)
    db.add(user_msg)

    # Gather full farmer context for grounded advisory
    crops = (await db.execute(select(Crop).where(Crop.user_id == current_user.id))).scalars().all()
    weather = (await db.execute(select(WeatherSnapshot).limit(1))).scalar_one_or_none()
    soil = (
        await db.execute(
            select(SoilSample)
            .where(SoilSample.user_id == current_user.id)
            .order_by(SoilSample.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    markets = (await db.execute(select(MarketPrice))).scalars().all()
    activities = (
        await db.execute(
            select(CalendarActivity)
            .where(CalendarActivity.user_id == current_user.id)
            .order_by(CalendarActivity.id.desc())
            .limit(5)
        )
    ).scalars().all()
    schemes = (await db.execute(select(GovernmentScheme).limit(4))).scalars().all()
    scans = (
        await db.execute(
            select(DiseaseScan)
            .where(DiseaseScan.user_id == current_user.id)
            .order_by(DiseaseScan.id.desc())
            .limit(3)
        )
    ).scalars().all()

    knowledge = (await db.execute(select(KnowledgeArticle).limit(12))).scalars().all()
    orchestration = await run_orchestrated_tools(
        prompt=prompt_text,
        user_state=current_user.state or "",
        user_district=current_user.district or "",
        user_country=current_user.country or "India",
        crops=crops,
        soil_sample=soil,
        schemes=schemes,
        scans=scans,
        activities=activities,
        knowledge_articles=knowledge,
        has_image=bool(image_bytes),
    )
    live_wx = (orchestration.get("data") or {}).get("weather")
    gem = await generate_gemini_chat_reply(
        prompt=prompt_text,
        user_name=current_user.full_name,
        district=current_user.district or "",
        country=current_user.country or "",
        language=reply_lang,
        crops=crops,
        live_weather=live_wx,
        fallback_weather=weather,
        soil=soil,
        markets=markets,
        history=prior_messages,
        activities=activities,
        schemes=schemes,
        scans=scans,
        image_bytes=image_bytes,
        mime_type=mime_type,
        orchestration=orchestration,
    )
    if gem:
        reply_text, model_name = gem
        ai_provider = f"Gemini Agent ({model_name})"
    else:
        reply_text = synthesize_grounded_reply(
            prompt=prompt_text,
            user_name=current_user.full_name,
            language=reply_lang,
            orchestration=orchestration,
            crops=crops,
            image_label=image_label,
        )
        ai_provider = "Mitra Live-Tool Agent"

    ai_msg = AiMessage(conversation_id=conv.id, role="assistant", content=reply_text)
    db.add(ai_msg)

    if reply_lang:
        conv.language = reply_lang
    if conv.title in ("New farm advisory", "Farm advisory"):
        conv.title = (prompt_text or image_label).strip()[:42]

    await db.commit()

    updated = await db.execute(
        select(AiConversation)
        .options(selectinload(AiConversation.messages))
        .where(AiConversation.id == conv.id)
        .execution_options(populate_existing=True)
    )
    return {
        "conversation": serialize_conv(updated.scalar_one()),
        "ai_provider": ai_provider,
        "tools_used": orchestration.get("tools_used", []),
        "sources": orchestration.get("sources", []),
    }


@router.post("/assistant/conversations/{conv_id}/messages")
async def send_chat_message(
    conv_id: int,
    payload: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AiConversation)
        .options(selectinload(AiConversation.messages))
        .where(AiConversation.id == conv_id, AiConversation.user_id == current_user.id)
    )
    conv = res.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    reply_lang = payload.language or conv.language or current_user.preferred_language or "English"
    return await _run_farmer_chat_turn(
        conv=conv,
        prompt_text=payload.content.strip(),
        reply_lang=reply_lang,
        current_user=current_user,
        db=db,
    )


@router.post("/assistant/conversations/{conv_id}/messages/media")
async def send_chat_media_message(
    conv_id: int,
    content: str = Form("Analyze this crop photo and tell me what to do."),
    language: str = Form("English"),
    image: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AiConversation)
        .options(selectinload(AiConversation.messages))
        .where(AiConversation.id == conv_id, AiConversation.user_id == current_user.id)
    )
    conv = res.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    raw: Optional[bytes] = None
    mime_type = "image/jpeg"
    label = ""
    if image and image.filename:
        raw = await image.read()
        mime_type = image.content_type or "image/jpeg"
        label = image.filename

    reply_lang = language or conv.language or current_user.preferred_language or "English"
    return await _run_farmer_chat_turn(
        conv=conv,
        prompt_text=(content or "Analyze this crop photo and tell me what to do.").strip(),
        reply_lang=reply_lang,
        current_user=current_user,
        db=db,
        image_bytes=raw,
        mime_type=mime_type,
        image_label=label,
    )


@router.delete("/assistant/conversations/{conv_id}")
async def delete_conversation(
    conv_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AiConversation).where(AiConversation.id == conv_id, AiConversation.user_id == current_user.id)
    )
    conv = res.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await db.delete(conv)
    await db.commit()
    return {"deleted": True}


# --- FARMING CALENDAR ---

def serialize_activity(a: CalendarActivity) -> dict:
    return {
        "id": a.id,
        "crop_id": a.crop_id,
        "title": a.title,
        "category": a.category,
        "field_name": a.field_name,
        "activity_date": a.activity_date,
        "activity_time": a.activity_time,
        "status": a.status,
        "notes": a.notes,
    }


@router.get("/calendar/activities")
async def list_activities(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(CalendarActivity)
        .where(CalendarActivity.user_id == current_user.id)
        .order_by(CalendarActivity.activity_date, CalendarActivity.id)
    )
    return {"activities": [serialize_activity(a) for a in res.scalars().all()]}


@router.post("/calendar/activities", status_code=status.HTTP_201_CREATED)
async def create_activity(
    payload: ActivityCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    act = CalendarActivity(
        user_id=current_user.id,
        crop_id=payload.crop_id,
        title=payload.title.strip(),
        category=payload.category,
        field_name=payload.field_name,
        activity_date=payload.activity_date,
        activity_time=payload.activity_time,
        notes=payload.notes,
        status="planned",
    )
    db.add(act)
    await db.commit()
    await db.refresh(act)
    return {"activity": serialize_activity(act)}


@router.patch("/calendar/activities/{activity_id}")
async def update_activity(
    activity_id: int,
    payload: ActivityUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(CalendarActivity).where(
            CalendarActivity.id == activity_id,
            CalendarActivity.user_id == current_user.id,
        )
    )
    act = res.scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(act, k, v)
    await db.commit()
    await db.refresh(act)
    return {"activity": serialize_activity(act)}


@router.delete("/calendar/activities/{activity_id}")
async def delete_activity(
    activity_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(CalendarActivity).where(
            CalendarActivity.id == activity_id,
            CalendarActivity.user_id == current_user.id,
        )
    )
    act = res.scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")
    await db.delete(act)
    await db.commit()
    return {"deleted": True}


# --- COMMUNITY ---

def serialize_post(p: CommunityPost, current_user_id: int) -> dict:
    liked_by = p.liked_by or []
    return {
        "id": p.id,
        "author_name": p.author_name,
        "author_initials": p.author_initials,
        "avatar_variant": p.avatar_variant,
        "group_name": p.group_name,
        "time_label": p.time_label,
        "content": p.content,
        "image_variant": p.image_variant,
        "likes_count": p.likes_count,
        "comments_count": len(p.comments) if p.comments is not None else p.comments_count,
        "liked": current_user_id in liked_by,
        "comments": [
            {
                "id": c.id,
                "author_name": c.author_name,
                "content": c.content,
            }
            for c in (p.comments or [])
        ],
    }


@router.get("/community")
async def get_community(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    posts_res = await db.execute(
        select(CommunityPost)
        .options(selectinload(CommunityPost.comments))
        .order_by(CommunityPost.id.desc())
    )
    groups_res = await db.execute(select(CommunityGroup).order_by(CommunityGroup.id))
    return {
        "posts": [serialize_post(p, current_user.id) for p in posts_res.scalars().all()],
        "groups": [
            {
                "id": g.id,
                "name": g.name,
                "members_label": g.members_label,
                "category": g.category,
            }
            for g in groups_res.scalars().all()
        ],
    }


@router.post("/community/posts", status_code=status.HTTP_201_CREATED)
async def create_post(
    payload: PostCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    initials = "".join(part[0].upper() for part in current_user.full_name.split()[:2]) or "AR"
    post = CommunityPost(
        user_id=current_user.id,
        author_name=current_user.full_name,
        author_initials=initials,
        avatar_variant=0,
        group_name=payload.group_name,
        time_label="Just now",
        content=payload.content.strip(),
        image_variant=0,
        likes_count=0,
        comments_count=0,
        liked_by=[],
    )
    db.add(post)
    current_user.community_points += 5
    await db.commit()

    res = await db.execute(
        select(CommunityPost).options(selectinload(CommunityPost.comments)).where(CommunityPost.id == post.id)
    )
    return {"post": serialize_post(res.scalar_one(), current_user.id)}


@router.post("/community/posts/{post_id}/like")
async def toggle_like(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(CommunityPost).options(selectinload(CommunityPost.comments)).where(CommunityPost.id == post_id)
    )
    post = res.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    liked_by = list(post.liked_by or [])
    if current_user.id in liked_by:
        liked_by.remove(current_user.id)
        post.likes_count = max(0, post.likes_count - 1)
    else:
        liked_by.append(current_user.id)
        post.likes_count += 1
    post.liked_by = liked_by
    await db.commit()
    await db.refresh(post)
    return {"post": serialize_post(post, current_user.id)}


@router.post("/community/posts/{post_id}/comments", status_code=status.HTTP_201_CREATED)
async def add_comment(
    post_id: int,
    payload: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(CommunityPost).where(CommunityPost.id == post_id))
    post = res.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    comment = CommunityComment(
        post_id=post.id,
        user_id=current_user.id,
        author_name=current_user.full_name,
        content=payload.content.strip(),
    )
    db.add(comment)
    post.comments_count += 1
    current_user.community_points += 2
    await db.commit()

    updated = await db.execute(
        select(CommunityPost)
        .options(selectinload(CommunityPost.comments))
        .where(CommunityPost.id == post_id)
        .execution_options(populate_existing=True)
    )
    return {"post": serialize_post(updated.scalar_one(), current_user.id)}


# --- KNOWLEDGE, SCHEMES, NOTIFICATIONS, CONTACT ---

@router.get("/knowledge")
async def list_knowledge(q: str = "", category: str = "", db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(KnowledgeArticle)
        .where(KnowledgeArticle.status == "Published")
        .order_by(KnowledgeArticle.id)
    )
    articles = res.scalars().all()
    if q:
        ql = q.lower()
        articles = [a for a in articles if ql in a.title.lower() or ql in a.category.lower() or ql in a.summary.lower()]
    if category and category != "All":
        articles = [a for a in articles if a.category.lower() == category.lower()]
    return {
        "articles": [
            {
                "id": a.id,
                "title": a.title,
                "category": a.category,
                "read_time": a.read_time,
                "author": a.author,
                "content_type": a.content_type,
                "summary": a.summary,
                "body": a.body,
                "status": a.status,
            }
            for a in articles
        ]
    }


@router.get("/schemes")
async def list_schemes(
    q: str = "",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    schemes_res = await db.execute(select(GovernmentScheme).order_by(GovernmentScheme.id))
    schemes = schemes_res.scalars().all()
    apps_res = await db.execute(select(SchemeApplication).where(SchemeApplication.user_id == current_user.id))
    apps = {a.scheme_id: a.status for a in apps_res.scalars().all()}

    if q:
        ql = q.lower()
        schemes = [s for s in schemes if ql in s.title.lower() or ql in s.provider.lower() or ql in s.category.lower()]

    return {
        "applications_count": len(apps),
        "approved_count": sum(1 for v in apps.values() if v == "Approved"),
        "schemes": [
            {
                "id": s.id,
                "title": s.title,
                "provider": s.provider,
                "category": s.category,
                "benefit_summary": s.benefit_summary,
                "eligibility_note": s.eligibility_note,
                "deadline_label": s.deadline_label,
                "status": s.status,
                "application_status": apps.get(s.id),
            }
            for s in schemes
        ],
    }


@router.post("/schemes/{scheme_id}/apply", status_code=status.HTTP_201_CREATED)
async def apply_scheme(
    scheme_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(
        select(SchemeApplication).where(
            SchemeApplication.user_id == current_user.id,
            SchemeApplication.scheme_id == scheme_id,
        )
    )
    app_row = existing.scalar_one_or_none()
    if not app_row:
        app_row = SchemeApplication(user_id=current_user.id, scheme_id=scheme_id, status="Submitted")
        db.add(app_row)
        await db.commit()
    return {"scheme_id": scheme_id, "application_status": app_row.status}


@router.get("/notifications")
async def list_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Notification)
        .where(Notification.user_id == current_user.id)
        .order_by(Notification.id.desc())
    )
    items = res.scalars().all()
    return {
        "unread_count": sum(1 for n in items if not n.is_read),
        "notifications": [
            {
                "id": n.id,
                "title": n.title,
                "category": n.category,
                "message": n.message,
                "priority": n.priority,
                "time_label": n.time_label,
                "is_read": n.is_read,
            }
            for n in items
        ],
    }


@router.patch("/notifications/{notif_id}/read")
async def mark_notification_read(
    notif_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Notification).where(Notification.id == notif_id, Notification.user_id == current_user.id)
    )
    notif = res.scalar_one_or_none()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    await db.commit()
    return {"id": notif.id, "is_read": True}


@router.post("/notifications/read-all")
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Notification).where(Notification.user_id == current_user.id))
    for n in res.scalars().all():
        n.is_read = True
    await db.commit()
    return {"ok": True}


@router.post("/contact", status_code=status.HTTP_201_CREATED)
async def submit_contact(payload: ContactCreate, db: AsyncSession = Depends(get_db)):
    msg = ContactMessage(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        email=payload.email.strip(),
        contact_type=payload.contact_type,
        message=payload.message.strip(),
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return {
        "id": msg.id,
        "status": "received",
        "message": "Thank you! Your inquiry has been recorded and our agronomy team will follow up shortly.",
    }
