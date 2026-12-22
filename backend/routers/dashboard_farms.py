from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import get_current_user
from database import get_db
from live_apis import fetch_agmarknet_prices, fetch_live_weather, fetch_nasa_agro_summary
from models import CalendarActivity, Crop, Farm, MarketPrice, User, WeatherSnapshot
from schemas import CropCreate, CropUpdate, FarmCreate, FarmUpdate

router = APIRouter(prefix="/api/v1", tags=["dashboard-farms-crops"])


def serialize_farm(f: Farm) -> dict:
    return {
        "id": f.id,
        "name": f.name,
        "location": f.location,
        "state": f.state,
        "area_ha": f.area_ha,
        "farming_type": f.farming_type,
        "active_fields": f.active_fields,
        "status": f.status,
        "progress_pct": f.progress_pct,
        "soil_type": f.soil_type,
    }


def serialize_crop(c: Crop) -> dict:
    return {
        "id": c.id,
        "farm_id": c.farm_id,
        "name": c.name,
        "variety": c.variety,
        "field_name": c.field_name,
        "area_ha": c.area_ha,
        "planted_date": c.planted_date,
        "planted_days_ago": c.planted_days_ago,
        "expected_harvest_date": c.expected_harvest_date,
        "days_to_harvest": c.days_to_harvest,
        "growth_stage": c.growth_stage,
        "growth_pct": c.growth_pct,
        "health_status": c.health_status,
        "health_score": c.health_score,
        "expected_yield_t_ha": c.expected_yield_t_ha,
        "yield_delta_note": c.yield_delta_note,
        "next_irrigation": c.next_irrigation,
        "last_fertilizer": c.last_fertilizer,
        "timeline": c.timeline or [],
    }


@router.get("/dashboard")
async def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    farms_res = await db.execute(select(Farm).where(Farm.user_id == current_user.id).order_by(Farm.id))
    farms = farms_res.scalars().all()

    crops_res = await db.execute(select(Crop).where(Crop.user_id == current_user.id).order_by(Crop.id))
    crops = crops_res.scalars().all()

    markets_res = await db.execute(select(MarketPrice).order_by(MarketPrice.id))
    markets = markets_res.scalars().all()

    user_loc = ", ".join(p for p in [current_user.district, current_user.country] if p) or "India"
    weather_query = current_user.district or current_user.country or ""
    weather = None
    if weather_query:
        weather_res = await db.execute(
            select(WeatherSnapshot).where(WeatherSnapshot.location.ilike(f"%{weather_query}%")).limit(1)
        )
        weather = weather_res.scalar_one_or_none()
    if not weather:
        w_any = await db.execute(select(WeatherSnapshot).limit(1))
        weather = w_any.scalar_one_or_none()

    act_res = await db.execute(
        select(CalendarActivity)
        .where(CalendarActivity.user_id == current_user.id)
        .order_by(CalendarActivity.id.desc())
        .limit(4)
    )
    activities = act_res.scalars().all()

    total_area = round(sum(f.area_ha for f in farms), 1)
    healthy_crops = [c for c in crops if c.health_status == "Healthy"]
    attention_crops = [c for c in crops if c.health_status == "Attention"]
    risk_crops = [c for c in crops if c.health_status == "At Risk"]

    healthy_ha = round(sum(c.area_ha for c in healthy_crops), 1)
    attention_ha = round(sum(c.area_ha for c in attention_crops), 1)
    risk_ha = round(sum(c.area_ha for c in risk_crops), 1)
    base_health = round(sum(c.health_score for c in crops) / len(crops)) if crops else 0
    base_harvest_t = round(sum(c.area_ha * c.expected_yield_t_ha for c in crops), 1)

    live_wx = await fetch_live_weather(user_loc)
    nasa_agro = None
    if live_wx:
        coords = live_wx["coordinates"]
        nasa_agro = await fetch_nasa_agro_summary(coords["lat"], coords["lon"])

    yield_factor = nasa_agro["yield_factor"] if nasa_agro else 1.0
    expected_harvest_t = round(base_harvest_t * yield_factor, 1)
    avg_health = base_health
    if base_health > 0 and live_wx and live_wx.get("soil_moisture_pct", 35) < 22:
        avg_health = max(65, base_health - 3)

    live_mandi = await fetch_agmarknet_prices()
    market_highlights = (
        [
            {
                "id": m["id"],
                "crop_name": m["crop_name"],
                "market_name": m["market_name"],
                "price_display": f"₹{int(m['price_per_quintal']):,} / q",
                "change_pct": m["change_pct"],
            }
            for m in live_mandi[:3]
        ]
        if live_mandi
        else [
            {
                "id": m.id,
                "crop_name": m.crop_name,
                "market_name": m.market_name,
                "price_display": f"{m.currency_symbol}{int(m.price_per_quintal):,} / q",
                "change_pct": m.change_pct,
            }
            for m in markets[:3]
        ]
    )

    field_label = (current_user.district or current_user.primary_farm_name or current_user.country or "YOUR FARM").upper()
    banner = (
        {
            "field": field_label,
            "temp_c": live_wx["temp_c"],
            "condition": live_wx["condition"],
            "feels_like_c": live_wx["feels_like_c"],
            "humidity_pct": live_wx["humidity_pct"],
            "wind_kmh": live_wx["wind_kmh"],
            "rain_chance_pct": live_wx["rain_chance_pct"],
            "advice_title": live_wx["advisory_title"],
            "advice_window": f"ET0 {live_wx['et0_mm']} mm/day · {live_wx['condition_rating']}",
            "source": live_wx["source"],
        }
        if live_wx
        else {
            "field": field_label,
            "temp_c": weather.temp_c if weather else 28,
            "condition": weather.condition if weather else "Clear skies",
            "feels_like_c": weather.feels_like_c if weather else 30,
            "humidity_pct": weather.humidity_pct if weather else 64,
            "wind_kmh": weather.wind_kmh if weather else 12,
            "rain_chance_pct": weather.rain_chance_pct if weather else 20,
            "advice_title": weather.advisory_title if weather else "Check local field forecast",
            "advice_window": f"Updated for {current_user.district or current_user.country or 'your farm'}",
            "source": "Cached Snapshot",
        }
    )

    return {
        "greeting_name": current_user.full_name.split()[0],
        "weather_banner": banner,
        "kpis": {
            "total_area_ha": total_area,
            "farms_count": len(farms),
            "active_crops_count": len(crops),
            "healthy_crops_count": len(healthy_crops),
            "expected_harvest_t": expected_harvest_t,
            "harvest_delta": (
                f"{((yield_factor - 1.0) * 100):+.1f}% live agro outlook (NASA POWER)"
                if nasa_agro and crops
                else "Add crops to project harvest"
                if not crops
                else "Based on active crops"
            ),
            "crop_health_pct": avg_health,
            "health_note": (
                f"Soil moisture {live_wx['soil_moisture_pct']}% · {live_wx['source']}"
                if live_wx and crops
                else "No active crops tracked yet"
                if not crops
                else "Monitored from active crops"
            ),
        },
        "health_breakdown": {
            "overall_pct": avg_health,
            "healthy_ha": healthy_ha,
            "attention_ha": attention_ha,
            "risk_ha": risk_ha,
        },
        "market_highlights": market_highlights,
        "recent_activities": [
            {
                "id": a.id,
                "category": a.category,
                "title": a.title,
                "subtitle": f"{a.field_name} · {a.activity_date} · {a.activity_time}",
            }
            for a in activities
        ],
        "recommendation": {
            "title": (
                live_wx["advisory_title"]
                if live_wx
                else "Add your farm details"
                if not farms
                else "Monitor field conditions"
            ),
            "body": (
                live_wx["advisory_body"]
                if live_wx
                else "Register your farms and active crops to unlock personalized irrigation and harvest advisories."
                if not crops
                else f"Review scheduled tasks across your {len(crops)} active crop(s)."
            ),
        },
        "agro_telemetry": nasa_agro,
    }


@router.get("/farms")
async def list_farms(
    q: str = "",
    status_filter: str = "",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Farm).where(Farm.user_id == current_user.id).order_by(Farm.id.desc()))
    farms = res.scalars().all()
    if q:
        ql = q.lower()
        farms = [f for f in farms if ql in f.name.lower() or ql in f.location.lower() or ql in f.farming_type.lower()]
    if status_filter and status_filter != "All":
        farms = [f for f in farms if f.status.lower() == status_filter.lower()]
    crops_res = await db.execute(select(Crop).where(Crop.user_id == current_user.id))
    user_crops = crops_res.scalars().all()
    total_harvest_t = round(sum(c.area_ha * c.expected_yield_t_ha for c in user_crops), 1)
    return {"farms": [serialize_farm(f) for f in farms], "total_harvest_t": total_harvest_t}


@router.post("/farms", status_code=status.HTTP_201_CREATED)
async def create_farm(
    payload: FarmCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    farm = Farm(
        user_id=current_user.id,
        name=payload.name.strip(),
        location=payload.location.strip(),
        state=payload.state.strip(),
        area_ha=payload.area_ha,
        farming_type=payload.farming_type,
        active_fields=payload.active_fields,
        status=payload.status,
        soil_type=payload.soil_type,
        progress_pct=85,
    )
    db.add(farm)
    await db.commit()
    await db.refresh(farm)
    return {"farm": serialize_farm(farm)}


@router.put("/farms/{farm_id}")
async def update_farm(
    farm_id: int,
    payload: FarmUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Farm).where(Farm.id == farm_id, Farm.user_id == current_user.id))
    farm = res.scalar_one_or_none()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(farm, k, v)
    await db.commit()
    await db.refresh(farm)
    return {"farm": serialize_farm(farm)}


@router.delete("/farms/{farm_id}")
async def delete_farm(
    farm_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Farm).where(Farm.id == farm_id, Farm.user_id == current_user.id))
    farm = res.scalar_one_or_none()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    await db.delete(farm)
    await db.commit()
    return {"deleted": True}


@router.get("/crops")
async def list_crops(
    q: str = "",
    status_filter: str = "",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Crop).where(Crop.user_id == current_user.id).order_by(Crop.id))
    crops = res.scalars().all()
    if q:
        ql = q.lower()
        crops = [c for c in crops if ql in c.name.lower() or ql in c.growth_stage.lower() or ql in c.field_name.lower()]
    if status_filter and status_filter != "All":
        crops = [c for c in crops if c.health_status.lower() == status_filter.lower()]

    loc_str = ", ".join(p for p in [current_user.district, current_user.country] if p) or "India"
    live_wx = await fetch_live_weather(loc_str)
    nasa = await fetch_nasa_agro_summary(live_wx["coordinates"]["lat"], live_wx["coordinates"]["lon"]) if live_wx else None
    yield_factor = nasa["yield_factor"] if nasa else 1.0

    enriched = []
    for c in crops:
        item = serialize_crop(c)
        item["adjusted_yield_t_ha"] = round(c.expected_yield_t_ha * yield_factor, 2)
        if live_wx:
            item["live_moisture_pct"] = live_wx["soil_moisture_pct"]
            item["live_et0_mm"] = live_wx["et0_mm"]
        enriched.append(item)

    return {
        "crops": enriched,
        "live_agro": {
            "weather_source": live_wx["source"] if live_wx else "Cached",
            "nasa_source": nasa["source"] if nasa else None,
            "avg_solar_mj_m2": nasa["avg_solar_mj_m2"] if nasa else None,
            "soil_moisture_pct": live_wx["soil_moisture_pct"] if live_wx else None,
            "advisory": live_wx["advisory_title"] if live_wx else None,
        },
    }


@router.post("/crops", status_code=status.HTTP_201_CREATED)
async def create_crop(
    payload: CropCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    timeline = [
        {"icon": "check", "stage": "Land preparation", "date": "Completed", "current": False},
        {"icon": "check", "stage": "Sowing", "date": f"Completed · {payload.planted_date}", "current": False},
        {"icon": "sprout", "stage": payload.growth_stage, "date": "Current stage", "current": True},
        {"icon": "farm", "stage": "Harvest", "date": f"Expected · {payload.expected_harvest_date}", "current": False},
    ]
    crop = Crop(
        user_id=current_user.id,
        farm_id=payload.farm_id,
        name=payload.name.strip(),
        variety=payload.variety,
        field_name=payload.field_name,
        area_ha=payload.area_ha,
        planted_date=payload.planted_date,
        expected_harvest_date=payload.expected_harvest_date,
        days_to_harvest=payload.days_to_harvest,
        growth_stage=payload.growth_stage,
        growth_pct=payload.growth_pct,
        health_status=payload.health_status,
        health_score=payload.health_score,
        expected_yield_t_ha=payload.expected_yield_t_ha,
        next_irrigation=payload.next_irrigation,
        last_fertilizer=payload.last_fertilizer,
        timeline=timeline,
    )
    db.add(crop)
    await db.commit()
    await db.refresh(crop)
    return {"crop": serialize_crop(crop)}


@router.get("/crops/{crop_id}")
async def get_crop(
    crop_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Crop).where(Crop.id == crop_id, Crop.user_id == current_user.id))
    crop = res.scalar_one_or_none()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    data = serialize_crop(crop)
    loc_str = ", ".join(p for p in [current_user.district, current_user.country] if p) or "India"
    live_wx = await fetch_live_weather(loc_str)
    if live_wx:
        nasa = await fetch_nasa_agro_summary(live_wx["coordinates"]["lat"], live_wx["coordinates"]["lon"])
        factor = nasa["yield_factor"] if nasa else 1.0
        data["adjusted_yield_t_ha"] = round(crop.expected_yield_t_ha * factor, 2)
        data["live_telemetry"] = {
            "weather_source": live_wx["source"],
            "temp_c": live_wx["temp_c"],
            "soil_moisture_pct": live_wx["soil_moisture_pct"],
            "et0_mm": live_wx["et0_mm"],
            "advisory": live_wx["advisory_title"],
            "avg_solar_mj_m2": nasa["avg_solar_mj_m2"] if nasa else None,
        }
    return {"crop": data}


@router.put("/crops/{crop_id}")
async def update_crop(
    crop_id: int,
    payload: CropUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Crop).where(Crop.id == crop_id, Crop.user_id == current_user.id))
    crop = res.scalar_one_or_none()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(crop, k, v)
    await db.commit()
    await db.refresh(crop)
    return {"crop": serialize_crop(crop)}
