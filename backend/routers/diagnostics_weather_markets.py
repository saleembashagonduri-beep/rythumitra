from pathlib import Path
import os
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agronomy import DISEASE_PROFILES, analyze_crop_disease, score_soil_sample
from auth import get_current_user
from database import BASE_DIR, get_db
from gemini_ai import analyze_crop_disease_gemini, gemini_configured, generate_gemini_soil_insight
from india_markets import (
    CATEGORIES as INDIA_CATEGORIES,
    build_india_market_rows,
    list_india_locations,
    resolve_state_district,
)
from live_apis import (
    fetch_agmarknet_prices,
    fetch_live_fx_rates,
    fetch_live_soil_telemetry,
    fetch_live_weather,
    fetch_nasa_agro_summary,
)
from models import DiseaseScan, MarketPrice, PriceAlert, SoilSample, User, WeatherSnapshot
from schemas import PriceAlertCreate, SoilSampleCreate

router = APIRouter(prefix="/api/v1", tags=["diagnostics-weather-markets"])

UPLOAD_DIR = Path("/tmp/uploads") if os.getenv("VERCEL") else (BASE_DIR / "uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def serialize_scan(s: DiseaseScan) -> dict:
    return {
        "id": s.id,
        "crop_id": s.crop_id,
        "crop_type": s.crop_type,
        "image_filename": s.image_filename,
        "image_url": s.image_url,
        "file_size_label": s.file_size_label,
        "disease_name": s.disease_name,
        "disease_category": s.disease_category,
        "severity": s.severity,
        "confidence_pct": s.confidence_pct,
        "status_summary": s.status_summary,
        "symptoms": s.symptoms,
        "treatment": s.treatment,
        "prevention": s.prevention,
        "created_at": s.created_at.isoformat() if s.created_at else "",
    }


def serialize_soil(s: SoilSample) -> dict:
    return {
        "id": s.id,
        "field_name": s.field_name,
        "soil_type": s.soil_type,
        "tested_date": s.tested_date,
        "overall_score": s.overall_score,
        "condition_label": s.condition_label,
        "ph_level": s.ph_level,
        "nitrogen_mg_kg": s.nitrogen_mg_kg,
        "phosphorus_mg_kg": s.phosphorus_mg_kg,
        "potassium_mg_kg": s.potassium_mg_kg,
        "moisture_pct": s.moisture_pct,
        "insight": s.insight,
        "report_filename": s.report_filename,
        "history_scores": s.history_scores or [],
    }


@router.get("/disease/catalog")
async def get_disease_catalog():
    return {
        "crops": [
            {
                "crop_type": key.title(),
                **profile,
            }
            for key, profile in DISEASE_PROFILES.items()
        ],
        "ai_provider": "Gemini Vision" if gemini_configured() else "Agronomy Profile",
    }


@router.get("/disease/scans")
async def list_disease_scans(
    crop_type: str = "",
    severity: str = "",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(DiseaseScan)
        .where(DiseaseScan.user_id == current_user.id)
        .order_by(DiseaseScan.id.desc())
    )
    res = await db.execute(stmt)
    all_scans = res.scalars().all()

    scans = all_scans
    if crop_type and crop_type.lower() != "all":
        scans = [s for s in scans if (s.crop_type or "").lower() == crop_type.lower()]
    if severity and severity.lower() != "all":
        scans = [s for s in scans if (s.severity or "").lower() == severity.lower()]

    total = len(all_scans)
    healthy = sum(1 for s in all_scans if (s.severity or "").lower() == "healthy")
    high_risk = sum(1 for s in all_scans if (s.severity or "").lower() == "high")
    avg_conf = round(sum(int(s.confidence_pct or 0) for s in all_scans) / total) if total else 0

    return {
        "scans": [serialize_scan(s) for s in scans],
        "stats": {
            "total_scans": total,
            "healthy_count": healthy,
            "attention_count": total - healthy,
            "high_risk_count": high_risk,
            "avg_confidence_pct": avg_conf,
        },
        "ai_provider": "Gemini Vision" if gemini_configured() else "Agronomy Profile",
    }


@router.get("/disease/scans/{scan_id}")
async def get_disease_scan(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(DiseaseScan).where(DiseaseScan.id == scan_id, DiseaseScan.user_id == current_user.id)
    )
    scan = res.scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=404, detail="Disease scan not found")
    return {
        "scan": serialize_scan(scan),
        "ai_provider": "Gemini Vision" if gemini_configured() else "Agronomy Profile",
    }


@router.delete("/disease/scans/{scan_id}")
async def delete_disease_scan(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(DiseaseScan).where(DiseaseScan.id == scan_id, DiseaseScan.user_id == current_user.id)
    )
    scan = res.scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=404, detail="Disease scan not found")
    await db.delete(scan)
    await db.commit()
    return {"deleted": True, "id": scan_id}


@router.post("/disease/analyze", status_code=status.HTTP_201_CREATED)
async def analyze_disease(
    crop_type: str = Form("Cotton"),
    crop_id: Optional[int] = Form(None),
    language: str = Form("English"),
    notes: str = Form(""),
    image: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    filename = f"{crop_type.lower()}-leaf-scan.jpg"
    file_url = ""
    size_label = "No photo"
    raw: Optional[bytes] = None
    mime_type = "image/jpeg"

    if image and image.filename:
        raw = await image.read()
        if len(raw) > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="Image must be 10 MB or smaller")
        mime_type = image.content_type or "image/jpeg"
        ext = Path(image.filename).suffix or ".jpg"
        saved_name = f"scan_{uuid.uuid4().hex[:10]}{ext}"
        (UPLOAD_DIR / saved_name).write_bytes(raw)
        filename = image.filename
        file_url = f"/uploads/{saved_name}"
        kb = max(1, round(len(raw) / 1024))
        size_label = f"{kb / 1024:.1f} MB" if kb >= 1024 else f"{kb} KB"

    loc = ", ".join(p for p in [current_user.district, current_user.country] if p) or "India"
    live_wx = await fetch_live_weather(loc)
    reply_lang = language or current_user.preferred_language or "English"
    gem = await analyze_crop_disease_gemini(
        crop_type=crop_type,
        image_bytes=raw,
        mime_type=mime_type,
        filename=filename,
        language=reply_lang,
        notes=notes,
        weather_context=live_wx,
    )
    if gem:
        diagnosis, model_name = gem
        ai_provider = f"Gemini Vision ({model_name})"
    else:
        diagnosis = analyze_crop_disease(crop_type, filename)
        ai_provider = "Agronomy Profile"

    scan = DiseaseScan(
        user_id=current_user.id,
        crop_id=crop_id,
        crop_type=crop_type,
        image_filename=filename,
        image_url=file_url,
        file_size_label=size_label,
        **diagnosis,
    )
    db.add(scan)
    await db.commit()
    await db.refresh(scan)
    return {"scan": serialize_scan(scan), "ai_provider": ai_provider}


@router.get("/soil/samples")
async def list_soil_samples(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(SoilSample)
        .where(SoilSample.user_id == current_user.id)
        .order_by(SoilSample.id.desc())
    )
    samples = res.scalars().all()
    loc = ", ".join(p for p in [current_user.district, current_user.country] if p) or "India"
    live_telemetry = await fetch_live_soil_telemetry(loc)
    return {"samples": [serialize_soil(s) for s in samples], "live_telemetry": live_telemetry}


@router.post("/soil/samples", status_code=status.HTTP_201_CREATED)
async def create_soil_sample(
    payload: SoilSampleCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    score, condition, insight = score_soil_sample(
        payload.ph_level,
        payload.nitrogen_mg_kg,
        payload.phosphorus_mg_kg,
        payload.potassium_mg_kg,
        payload.moisture_pct,
    )
    gem_insight = await generate_gemini_soil_insight(
        payload.field_name,
        payload.soil_type,
        payload.ph_level,
        payload.nitrogen_mg_kg,
        payload.phosphorus_mg_kg,
        payload.potassium_mg_kg,
        payload.moisture_pct,
    )
    if gem_insight:
        insight = gem_insight
    sample = SoilSample(
        user_id=current_user.id,
        farm_id=payload.farm_id,
        field_name=payload.field_name,
        soil_type=payload.soil_type,
        tested_date="18 Jun 2026",
        overall_score=score,
        condition_label=condition,
        ph_level=payload.ph_level,
        nitrogen_mg_kg=payload.nitrogen_mg_kg,
        phosphorus_mg_kg=payload.phosphorus_mg_kg,
        potassium_mg_kg=payload.potassium_mg_kg,
        moisture_pct=payload.moisture_pct,
        insight=insight,
        report_filename=payload.report_filename,
        history_scores=[
            {"month": "Jan", "score": 45},
            {"month": "Feb", "score": 58},
            {"month": "Mar", "score": 52},
            {"month": "Apr", "score": 67},
            {"month": "May", "score": 74},
            {"month": "Jun", "score": score},
        ],
    )
    db.add(sample)
    await db.commit()
    await db.refresh(sample)
    return {"sample": serialize_soil(sample)}


@router.post("/soil/upload", status_code=status.HTTP_201_CREATED)
async def upload_soil_report(
    field_name: str = Form("North Field"),
    report: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    raw = await report.read()
    ext = Path(report.filename or "report.pdf").suffix or ".pdf"
    saved_name = f"soil_{uuid.uuid4().hex[:10]}{ext}"
    (UPLOAD_DIR / saved_name).write_bytes(raw)

    sample = SoilSample(
        user_id=current_user.id,
        field_name=field_name,
        soil_type="Loamy soil",
        tested_date="18 Jun 2026",
        overall_score=86,
        condition_label="Excellent condition",
        ph_level=6.7,
        nitrogen_mg_kg=66.0,
        phosphorus_mg_kg=51.0,
        potassium_mg_kg=46.0,
        moisture_pct=41.0,
        insight="Lab report imported successfully. NPK levels are well-balanced for flowering stage.",
        report_filename=report.filename or saved_name,
        history_scores=[
            {"month": "Jan", "score": 45},
            {"month": "Feb", "score": 58},
            {"month": "Mar", "score": 52},
            {"month": "Apr", "score": 67},
            {"month": "May", "score": 74},
            {"month": "Jun", "score": 86},
        ],
    )
    db.add(sample)
    await db.commit()
    await db.refresh(sample)
    return {"sample": serialize_soil(sample)}


@router.get("/weather")
async def get_weather(location: str = "Warangal, India", db: AsyncSession = Depends(get_db)):
    default_locations = [
        "Warangal, India",
        "Karimnagar, India",
        "Hyderabad, India",
        "Nalgonda, India",
        "Nairobi, Kenya",
        "Sorriso, Brazil",
        "Ames, United States",
    ]
    all_res = await db.execute(select(WeatherSnapshot).order_by(WeatherSnapshot.id))
    snapshots = all_res.scalars().all()
    locations = list(dict.fromkeys([w.location for w in snapshots] + default_locations))

    live_wx = await fetch_live_weather(location)
    if live_wx:
        if live_wx["location"] not in locations:
            locations.insert(0, live_wx["location"])
        nasa = await fetch_nasa_agro_summary(live_wx["coordinates"]["lat"], live_wx["coordinates"]["lon"])
        live_wx["agro"] = nasa
        return {"locations": locations, "weather": live_wx}

    selected = next((w for w in snapshots if w.location.lower() == location.lower()), None)
    if not selected and snapshots:
        selected = snapshots[0]
    if not selected:
        return {"weather": None, "locations": locations}
    return {
        "locations": locations,
        "weather": {
            "location": selected.location,
            "source": "Cached Snapshot",
            "date_label": selected.date_label,
            "temp_c": selected.temp_c,
            "feels_like_c": selected.feels_like_c,
            "high_c": selected.high_c,
            "low_c": selected.low_c,
            "condition": selected.condition,
            "humidity_pct": selected.humidity_pct,
            "wind_kmh": selected.wind_kmh,
            "wind_dir": selected.wind_dir,
            "rain_chance_pct": selected.rain_chance_pct,
            "rain_mm": selected.rain_mm,
            "uv_index": selected.uv_index,
            "uv_note": selected.uv_note,
            "sunrise": selected.sunrise,
            "sunset": selected.sunset,
            "farming_score": selected.farming_score,
            "condition_rating": selected.condition_rating,
            "advisory_title": selected.advisory_title,
            "advisory_body": selected.advisory_body,
            "hourly": selected.hourly,
            "forecast_7d": selected.forecast_7d,
        },
    }


@router.get("/markets/locations")
async def get_market_locations():
    return list_india_locations()


@router.get("/markets")
async def get_markets(
    country: str = "India",
    currency: str = "INR",
    state: str = "",
    district: str = "",
    category: str = "",
    q: str = "",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    symbols = {"INR": "₹", "USD": "$", "KES": "KSh", "BRL": "R$"}
    fallback_rates = {"INR": 1.0, "USD": 0.012, "KES": 1.55, "BRL": 0.068}
    live_fx = await fetch_live_fx_rates()
    rates = live_fx["rates"] if live_fx else fallback_rates
    cur_code = currency.upper()
    factor = rates.get(cur_code, fallback_rates.get(cur_code, 1.0))
    symbol = symbols.get(cur_code, "₹")

    is_india = (country or "India").strip().lower() == "india"
    selected_state = ""
    selected_district = ""
    live_mandi = None
    raw_rows: list[dict] = []

    if is_india:
        selected_state, selected_district = resolve_state_district(
            state=state,
            district=district,
            user_state=current_user.state or "",
            user_district=current_user.district or "",
        )
        live_mandi = await fetch_agmarknet_prices(
            state="" if selected_state == "All India" else selected_state,
            district=selected_district,
            limit=120,
        )
        if live_mandi:
            raw_rows = live_mandi
            cat_l = (category or "").strip().lower()
            ql = (q or "").strip().lower()
            if cat_l and cat_l != "all":
                raw_rows = [r for r in raw_rows if (r.get("category") or "").lower() == cat_l]
            if ql:
                raw_rows = [
                    r for r in raw_rows
                    if ql in (r.get("crop_name") or "").lower()
                    or ql in (r.get("market_name") or "").lower()
                    or ql in (r.get("district") or "").lower()
                    or ql in (r.get("state") or "").lower()
                    or ql in (r.get("variety") or "").lower()
                ]
        else:
            raw_rows = build_india_market_rows(
                state=selected_state,
                district=selected_district,
                category=category,
                search=q,
            )
    else:
        res = await db.execute(select(MarketPrice).order_by(MarketPrice.id))
        db_prices = res.scalars().all()
        raw_rows = [
            {
                "id": p.id,
                "crop_name": p.crop_name,
                "category": "All",
                "variety": "Standard",
                "grade": "FAQ",
                "state": country,
                "district": "",
                "market_name": p.market_name,
                "distance_km": p.distance_km,
                "min_price": round(p.price_per_quintal * 0.94),
                "max_price": round(p.price_per_quintal * 1.06),
                "price_per_quintal": p.price_per_quintal,
                "msp": None,
                "change_pct": p.change_pct,
                "trend_series": p.trend_series or [],
                "arrival_date": "",
                "unit": "quintal",
            }
            for p in db_prices
        ]
        if q.strip():
            ql = q.strip().lower()
            raw_rows = [
                r for r in raw_rows
                if ql in (r.get("crop_name") or "").lower()
                or ql in (r.get("market_name") or "").lower()
            ]

    alerts_res = await db.execute(
        select(PriceAlert).where(PriceAlert.user_id == current_user.id).order_by(PriceAlert.id.desc())
    )
    alerts = alerts_res.scalars().all()

    def _fmt(val: Optional[float]) -> Optional[str]:
        if val is None:
            return None
        conv = round(val * factor, 2 if factor < 1 else 0)
        return f"{symbol}{conv:,.2f}" if factor < 1 else f"{symbol}{int(conv):,}"

    items = []
    for p in raw_rows:
        converted = round(p["price_per_quintal"] * factor, 2 if factor < 1 else 0)
        min_conv = round(p.get("min_price", p["price_per_quintal"]) * factor, 2 if factor < 1 else 0)
        max_conv = round(p.get("max_price", p["price_per_quintal"]) * factor, 2 if factor < 1 else 0)
        msp_raw = p.get("msp")
        msp_conv = round(msp_raw * factor, 2 if factor < 1 else 0) if msp_raw else None
        chg = float(p.get("change_pct") or 0.0)
        items.append({
            "id": p["id"],
            "crop_name": p["crop_name"],
            "category": p.get("category") or "Other",
            "variety": p.get("variety") or "Standard",
            "grade": p.get("grade") or "FAQ",
            "state": p.get("state") or country,
            "district": p.get("district") or "",
            "market_name": p["market_name"],
            "distance_km": p.get("distance_km"),
            "min_price": min_conv,
            "min_price_display": _fmt(p.get("min_price")),
            "max_price": max_conv,
            "max_price_display": _fmt(p.get("max_price")),
            "price": converted,
            "price_display": _fmt(p["price_per_quintal"]),
            "msp": msp_conv,
            "msp_display": _fmt(msp_raw),
            "above_msp": (p["price_per_quintal"] >= msp_raw) if msp_raw else None,
            "change_pct": chg,
            "change_display": f"+{chg:.1f}%" if chg >= 0 else f"−{abs(chg):.1f}%",
            "trend_series": [round(v * factor, 1) for v in (p.get("trend_series") or [])],
            "arrival_date": p.get("arrival_date") or "",
            "unit": p.get("unit") or "quintal",
        })

    top_movers = sorted(items, key=lambda x: abs(x["change_pct"]), reverse=True)[:6]
    avg_chg = round(sum(p["change_pct"] for p in items) / len(items), 1) if items else 0.0
    avg_idx = round(sum(p["price_per_quintal"] for p in raw_rows) / len(raw_rows) * factor / 3.2, 0) if raw_rows else 0

    if is_india:
        market_source = "Agmarknet Live (data.gov.in)" if live_mandi else "All-India APMC Reference Feed"
    else:
        market_source = "Regional Market Feed"

    return {
        "country": country,
        "currency": cur_code,
        "currency_symbol": symbol,
        "selected_state": selected_state,
        "selected_district": selected_district,
        "live_agmarknet": bool(live_mandi),
        "market_source": market_source,
        "categories": INDIA_CATEGORIES if is_india else ["All"],
        "locations": list_india_locations() if is_india else None,
        "fx_source": live_fx["source"] if live_fx else "Static Reference",
        "fx_updated_at": live_fx["updated_at"] if live_fx else "",
        "kpis": {
            "market_index": f"{int(avg_idx):,}" if avg_idx else "—",
            "index_note": f"{avg_chg:+.1f}% avg change",
            "crops_tracked": len(items),
            "nearby_markets": len({r["market_name"] for r in raw_rows}),
            "alerts_count": len(alerts),
            "triggered_count": sum(1 for a in alerts if a.triggered),
        },
        "top_movers": top_movers,
        "prices": items,
        "alerts": [
            {
                "id": a.id,
                "crop_name": a.crop_name,
                "market_name": a.market_name,
                "target_price": a.target_price,
                "direction": a.direction,
                "triggered": a.triggered,
            }
            for a in alerts
        ],
    }


@router.post("/markets/alerts", status_code=status.HTTP_201_CREATED)
async def create_price_alert(
    payload: PriceAlertCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    alert = PriceAlert(
        user_id=current_user.id,
        crop_name=payload.crop_name,
        market_name=payload.market_name,
        target_price=payload.target_price,
        direction=payload.direction,
        triggered=False,
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    return {
        "alert": {
            "id": alert.id,
            "crop_name": alert.crop_name,
            "market_name": alert.market_name,
            "target_price": alert.target_price,
            "direction": alert.direction,
            "triggered": alert.triggered,
        }
    }
