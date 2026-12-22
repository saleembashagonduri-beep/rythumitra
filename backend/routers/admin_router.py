from datetime import datetime, timezone
import csv
import io

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import hash_password, require_admin
from database import get_db
from models import DiseaseScan, Farm, KnowledgeArticle, User
from schemas import AdminContentCreate, AdminContentUpdate, AdminUserCreate, AdminUserStatusUpdate

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


@router.get("/overview")
async def admin_overview(db: AsyncSession = Depends(get_db)):
    user_count = int((await db.execute(select(func.count(User.id)))).scalar() or 0)
    active_count = int((await db.execute(select(func.count(User.id)).where(User.status == "Active"))).scalar() or 0)
    farm_count = int((await db.execute(select(func.count(Farm.id)))).scalar() or 0)
    scan_count = int((await db.execute(select(func.count(DiseaseScan.id)))).scalar() or 0)
    countries_res = await db.execute(select(func.count(func.distinct(User.country))).where(User.country != ""))
    country_count = int(countries_res.scalar() or 0)
    active_pct = round((active_count / user_count) * 100, 1) if user_count else 0.0

    return {
        "kpis": {
            "total_farmers": str(user_count),
            "local_users": user_count,
            "active_today": str(active_count),
            "active_rate_note": f"{active_pct}% active accounts",
            "countries": str(country_count),
            "farms_managed": str(farm_count),
            "local_farms": farm_count,
            "local_scans": scan_count,
        },
        "system_health": [
            {"service": "Users registered", "uptime": f"{user_count}"},
            {"service": "Active accounts", "uptime": f"{active_count}"},
            {"service": "Farms synced", "uptime": f"{farm_count}"},
            {"service": "Disease scans", "uptime": f"{scan_count}"},
        ],
    }


@router.get("/users")
async def admin_list_users(q: str = "", status_filter: str = "", db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(User).order_by(User.id))
    users = res.scalars().all()
    if q:
        ql = q.lower()
        users = [u for u in users if ql in u.full_name.lower() or ql in u.country.lower() or ql in u.role.lower()]
    if status_filter and status_filter != "All":
        users = [u for u in users if u.status.lower() == status_filter.lower()]
    return {
        "users": [
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "country": u.country,
                "role": u.role,
                "joined_label": u.joined_label,
                "status": u.status,
            }
            for u in users
        ]
    }


@router.post("/users", status_code=status.HTTP_201_CREATED)
async def admin_create_user(payload: AdminUserCreate, db: AsyncSession = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        password_hash=hash_password("rythumitra123"),
        country=payload.country,
        role=payload.role,
        status=payload.status,
        joined_label=datetime.now(timezone.utc).strftime("%d %b %Y"),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "country": user.country,
            "role": user.role,
            "joined_label": user.joined_label,
            "status": user.status,
        }
    }


@router.patch("/users/{user_id}")
async def admin_update_user(
    user_id: int,
    payload: AdminUserStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(User).where(User.id == user_id))
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.status = payload.status
    if payload.role:
        user.role = payload.role
    await db.commit()
    return {"id": user.id, "status": user.status, "role": user.role}


@router.get("/content")
async def admin_list_content(q: str = "", status_filter: str = "", db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(KnowledgeArticle).order_by(KnowledgeArticle.id))
    items = res.scalars().all()
    if q:
        ql = q.lower()
        items = [c for c in items if ql in c.title.lower() or ql in c.author.lower() or ql in c.content_type.lower()]
    if status_filter and status_filter != "All":
        items = [c for c in items if c.status.lower() == status_filter.lower()]
    return {
        "content": [
            {
                "id": c.id,
                "title": c.title,
                "content_type": c.content_type,
                "author": c.author,
                "updated_label": c.updated_label,
                "status": c.status,
                "category": c.category,
                "summary": c.summary,
            }
            for c in items
        ]
    }


@router.post("/content", status_code=status.HTTP_201_CREATED)
async def admin_create_content(payload: AdminContentCreate, db: AsyncSession = Depends(get_db)):
    item = KnowledgeArticle(
        title=payload.title.strip(),
        content_type=payload.content_type,
        author=payload.author,
        category=payload.category,
        summary=payload.summary or "Published via Rythu Mitra editorial portal.",
        body=payload.body or payload.summary,
        status=payload.status,
        updated_label="Just now",
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return {
        "item": {
            "id": item.id,
            "title": item.title,
            "content_type": item.content_type,
            "author": item.author,
            "updated_label": item.updated_label,
            "status": item.status,
        }
    }


@router.patch("/content/{content_id}")
async def admin_update_content(
    content_id: int,
    payload: AdminContentUpdate,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(KnowledgeArticle).where(KnowledgeArticle.id == content_id))
    item = res.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Content item not found")
    item.status = payload.status
    item.updated_label = "Just now"
    await db.commit()
    return {"id": item.id, "status": item.status}


@router.get("/analytics")
async def admin_analytics(db: AsyncSession = Depends(get_db)):
    users = (await db.execute(select(User))).scalars().all()
    scans = (await db.execute(select(DiseaseScan))).scalars().all()
    user_country = {u.id: (u.country or "Unspecified") for u in users}
    by_country: dict[str, dict] = {}
    for u in users:
        c = u.country or "Unspecified"
        bucket = by_country.setdefault(c, {"users": 0, "active": 0, "scans": 0})
        bucket["users"] += 1
        if u.status == "Active":
            bucket["active"] += 1
    for s in scans:
        c = user_country.get(s.user_id, "Unspecified")
        if c in by_country:
            by_country[c]["scans"] += 1

    rows = []
    for country_name, vals in sorted(by_country.items(), key=lambda kv: -kv[1]["users"]):
        eng = round((vals["active"] / vals["users"]) * 100) if vals["users"] else 0
        rows.append({
            "country": country_name,
            "active_users": str(vals["active"]),
            "growth": f"{vals['users']} total",
            "ai_scans": str(vals["scans"]),
            "engagement": f"{eng}%",
        })
    return {"rows": rows}


@router.get("/export")
async def admin_export_csv(db: AsyncSession = Depends(get_db)):
    users = (await db.execute(select(User).order_by(User.id))).scalars().all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Name", "Email", "Country", "Role", "Status", "Joined"])
    for u in users:
        writer.writerow([u.id, u.full_name, u.email, u.country, u.role, u.status, u.joined_label])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=rythu-mitra-report.csv"},
    )
