"""Google Gemini API integration for Mitra AI Assistant, Vision Disease Detection, and Soil insights.

Uses the official Gemini REST API (`generativelanguage.googleapis.com`) via httpx so Vercel
serverless deployments stay lightweight. Automatically falls back to deterministic agronomy
heuristics whenever `GEMINI_API_KEY` is unset, `DISABLE_LIVE_APIS=1`, or an upstream call fails.
"""

import base64
import json
import logging
import os
import re
from typing import Any, Optional

import httpx

logger = logging.getLogger("rythu_mitra.gemini")
_TIMEOUT = 15.0
_DEFAULT_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-flash-latest",
    "gemini-2.5-flash",
)


def _live_disabled() -> bool:
    return (os.getenv("DISABLE_LIVE_APIS") or "").strip().lower() in ("1", "true", "yes")


def _api_key() -> str:
    return (os.getenv("GEMINI_API_KEY") or "").strip()


def gemini_configured() -> bool:
    return bool(_api_key()) and not _live_disabled()


def _model_candidates() -> list[str]:
    custom = (os.getenv("GEMINI_MODEL") or "").strip()
    if custom:
        return [custom, *[m for m in _DEFAULT_MODELS if m != custom]]
    return list(_DEFAULT_MODELS)


async def _call_gemini(payload: dict[str, Any]) -> Optional[tuple[str, str]]:
    key = _api_key()
    if not key or _live_disabled():
        return None

    for model in _model_candidates():
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                r = await client.post(url, params={"key": key}, json=payload)
                if r.status_code in (404, 429, 500, 503):
                    logger.warning("Gemini model %s returned HTTP %s: %s", model, r.status_code, (getattr(r, "text", "") or "")[:240])
                    continue
                if r.status_code != 200:
                    logger.warning("Gemini model %s returned HTTP %s: %s", model, r.status_code, (getattr(r, "text", "") or "")[:240])
                    return None
                data = r.json()
        except Exception as exc:
            logger.warning("Gemini request failed for %s: %s", model, exc)
            return None

        candidates = data.get("candidates") or []
        if not candidates:
            continue
        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        text = "".join(str(p.get("text") or "") for p in parts).strip()
        if text:
            return text, model

    return None


async def generate_gemini_chat_reply(
    prompt: str,
    user_name: str,
    district: str,
    country: str,
    language: str,
    crops: list,
    live_weather: Optional[dict],
    fallback_weather: Optional[object],
    soil: Optional[object],
    markets: list,
    history: Optional[list] = None,
    activities: Optional[list] = None,
    schemes: Optional[list] = None,
    scans: Optional[list] = None,
    image_bytes: Optional[bytes] = None,
    mime_type: str = "image/jpeg",
    orchestration: Optional[dict] = None,
) -> Optional[tuple[str, str]]:
    crop_lines = [
        f"- {c.name} ({c.field_name}, {c.growth_stage}, {c.health_status}, score {c.health_score}/100, est {c.expected_yield_t_ha} t/ha, harvest in {c.days_to_harvest}d)"
        for c in crops[:6]
    ]
    if live_weather:
        wx_line = (
            f"{live_weather.get('location')}: {live_weather.get('temp_c')}C, "
            f"{live_weather.get('condition')}, humidity {live_weather.get('humidity_pct')}%, "
            f"wind {live_weather.get('wind_kmh')} km/h, rain chance {live_weather.get('rain_chance_pct')}%, "
            f"soil moisture {live_weather.get('soil_moisture_pct')}%, ET0 {live_weather.get('et0_mm')} mm/day"
        )
    elif fallback_weather:
        wx_line = (
            f"{fallback_weather.location}: {fallback_weather.temp_c}C, {fallback_weather.condition}, "
            f"humidity {fallback_weather.humidity_pct}%, rain chance {fallback_weather.rain_chance_pct}%"
        )
    else:
        wx_line = "No live weather snapshot"

    soil_line = (
        f"{soil.field_name} ({soil.soil_type}, {soil.tested_date}): pH {soil.ph_level}, "
        f"N {soil.nitrogen_mg_kg}, P {soil.phosphorus_mg_kg}, K {soil.potassium_mg_kg} mg/kg, moisture {soil.moisture_pct}%"
        if soil
        else "No recent soil sample"
    )
    market_line = (
        ", ".join(
            f"{m.crop_name} {m.currency_symbol}{int(m.price_per_quintal)}/q ({m.change_pct:+.1f}%)"
            for m in markets[:4]
        )
        or "Standard regional rates"
    )
    task_line = (
        "; ".join(
            f"{a.title} ({a.field_name}, {a.activity_date} {a.activity_time}, {a.status})"
            for a in (activities or [])[:4]
        )
        or "No scheduled tasks"
    )
    scheme_line = (
        ", ".join(f"{s.title} ({s.benefit_summary})" for s in (schemes or [])[:4])
        or "No scheme records"
    )
    scan_line = (
        "; ".join(
            f"{sc.crop_type}: {sc.disease_name} ({sc.severity}, {sc.confidence_pct}%)"
            for sc in (scans or [])[:3]
        )
        or "No recent disease scans"
    )

    orch_block = ""
    if orchestration:
        tools_list = ", ".join(orchestration.get("tools_used") or []) or "none"
        src_list = ", ".join(s.get("name", "") for s in (orchestration.get("sources") or []) if s.get("name")) or "internal DB"
        orch_json = json.dumps(orchestration.get("data") or {}, ensure_ascii=False, default=str)[:4500]
        orch_block = (
            f"\n\nAutonomous Agent Tools Executed: {tools_list}\n"
            f"Verified Sources: {src_list}\n"
            f"Tool Results JSON:\n{orch_json}\n"
        )

    system_text = (
        f"You are RYTHU MITRA AI, a friendly, practical agricultural advisor assisting {user_name} in {district or 'their region'}, {country or 'their country'}. "
        f"Always respond strictly in {language or 'English'} using natural, simple, everyday language that an ordinary farmer can easily read and listen to. "
        "Answer the farmer's exact question directly and conversationally in short, clear paragraphs or brief bullet points — do NOT use robotic section labels like '1) Direct Answer', '2) Key Live Numbers / Findings', '3) Step-by-Step Action', '4) Risks & Precautions', or '5) Data Source Attribution'. "
        "Weave in relevant live numbers (weather, soil, prices) and a brief safety or source note naturally only when they directly help answer the question. "
        "Do NOT invent live prices, weather forecasts, subsidies, or unsupported pesticide dosages. If key farm info (like soil type or water source) is missing, ask one short follow-up question. "
        "If an image is attached, inspect the leaf, pest, or soil closely and explain the likely issue, safe treatment, prevention, and advise expert verification if uncertain. "
        "Ground your answers in the farmer's live context and tool outputs below:\n"
        f"Weather: {wx_line}\n"
        f"Soil: {soil_line}\n"
        f"Markets: {market_line}\n"
        f"Upcoming Tasks: {task_line}\n"
        f"Recent Disease Scans: {scan_line}\n"
        f"Eligible Govt Schemes: {scheme_line}\n"
        "Crops:\n" + ("\n".join(crop_lines) if crop_lines else "- No crops logged yet")
        + orch_block
    )

    raw_contents: list[dict[str, Any]] = []
    for msg in (history or [])[-8:]:
        role = "model" if getattr(msg, "role", "user") == "assistant" else "user"
        text = (getattr(msg, "content", "") or "").strip()
        if not text:
            continue
        if raw_contents and raw_contents[-1]["role"] == role:
            raw_contents[-1]["parts"][0]["text"] += f"\n{text}"
        else:
            raw_contents.append({"role": role, "parts": [{"text": text}]})

    # Gemini REST API requires multiturn conversations to start with a "user" turn.
    while raw_contents and raw_contents[0]["role"] == "model":
        raw_contents.pop(0)

    user_parts: list[dict[str, Any]] = []
    if image_bytes and len(image_bytes) <= 6 * 1024 * 1024:
        clean_mime = mime_type if mime_type.startswith("image/") else "image/jpeg"
        user_parts.append({
            "inline_data": {
                "mime_type": clean_mime,
                "data": base64.b64encode(image_bytes).decode("ascii"),
            }
        })
    user_parts.append({"text": (prompt or "Please examine this photo and advise me.").strip()})

    contents = raw_contents
    if contents and contents[-1]["role"] == "user":
        if not image_bytes and contents[-1]["parts"][0].get("text") == prompt.strip():
            contents[-1] = {"role": "user", "parts": user_parts}
        else:
            contents[-1]["parts"].extend(user_parts)
    else:
        contents.append({"role": "user", "parts": user_parts})

    payload = {
        "system_instruction": {"parts": [{"text": system_text}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.35, "maxOutputTokens": 1200},
    }
    return await _call_gemini(payload)


def _strip_code_fence(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


async def analyze_crop_disease_gemini(
    crop_type: str,
    image_bytes: Optional[bytes] = None,
    mime_type: str = "image/jpeg",
    filename: str = "",
    language: str = "English",
    notes: str = "",
    weather_context: Optional[dict] = None,
) -> Optional[tuple[dict[str, Any], str]]:
    if not gemini_configured():
        return None

    parts: list[dict[str, Any]] = []
    if image_bytes and len(image_bytes) <= 8 * 1024 * 1024:
        clean_mime = mime_type if mime_type.startswith("image/") else "image/jpeg"
        parts.append({
            "inline_data": {
                "mime_type": clean_mime,
                "data": base64.b64encode(image_bytes).decode("ascii"),
            }
        })

    wx_note = ""
    if weather_context:
        wx_note = (
            f" Local weather: {weather_context.get('temp_c')}C, "
            f"humidity {weather_context.get('humidity_pct')}%, "
            f"rain chance {weather_context.get('rain_chance_pct')}%, "
            f"condition {weather_context.get('condition')}."
        )
    farmer_note = f" Farmer observation: {notes.strip()}." if (notes or "").strip() else ""

    instruction = (
        f"You are an expert plant pathologist. Analyze the {'attached crop photo' if image_bytes else 'crop request'} "
        f"for {crop_type} (filename: {filename}).{wx_note}{farmer_note} "
        f"Write every JSON string value in {language or 'English'} (except severity which must be one of "
        "'Healthy', 'Low', 'Moderate', or 'High'). "
        "Return ONLY valid JSON with exact keys: "
        "disease_name (string), disease_category (string), severity ('Healthy' | 'Low' | 'Moderate' | 'High'), "
        "confidence_pct (integer 55-99), status_summary (one concise sentence), "
        "symptoms (concise string), treatment (specific organic & chemical guidance with safe timing), "
        "prevention (concise string)."
    )
    parts.append({"text": instruction})

    payload = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 1200,
            "responseMimeType": "application/json",
        },
    }
    res = await _call_gemini(payload)
    if not res:
        return None

    raw_text, model = res
    try:
        parsed = json.loads(_strip_code_fence(raw_text))
    except Exception:
        return None
    if not isinstance(parsed, dict) or not parsed.get("disease_name"):
        return None

    try:
        conf = max(55, min(99, int(parsed.get("confidence_pct", 90))))
    except (TypeError, ValueError):
        conf = 90

    return {
        "disease_name": str(parsed["disease_name"])[:120],
        "disease_category": str(parsed.get("disease_category") or "Plant Pathology Assessment")[:120],
        "severity": str(parsed.get("severity") or "Moderate")[:40],
        "confidence_pct": conf,
        "status_summary": str(parsed.get("status_summary") or "Inspect leaf canopy closely and follow treatment guidance.")[:300],
        "symptoms": str(parsed.get("symptoms") or "Visual symptoms evaluated by Gemini Vision.")[:500],
        "treatment": str(parsed.get("treatment") or "Apply targeted integrated pest/disease management spray as recommended.")[:500],
        "prevention": str(parsed.get("prevention") or "Scout fields weekly and ensure balanced nutrition and spacing.")[:500],
    }, model


async def generate_gemini_soil_insight(
    field_name: str,
    soil_type: str,
    ph: float,
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    moisture: float,
) -> Optional[str]:
    if not gemini_configured():
        return None

    prompt = (
        f"Give a single 1-2 sentence agronomic recommendation (under 40 words) for {field_name} ({soil_type}): "
        f"pH={ph}, N={nitrogen} mg/kg, P={phosphorus} mg/kg, K={potassium} mg/kg, moisture={moisture}%."
    )
    res = await _call_gemini({
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 120},
    })
    return res[0] if res else None
