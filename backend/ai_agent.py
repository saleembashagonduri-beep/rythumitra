"""RYTHU MITRA Autonomous AI Farmer Agent & Specialized Tool Orchestrator.

Automatically detects farmer intent(s), extracts location/crop/area entities from
natural-language questions (multilingual), executes real specialized agricultural
tools in parallel against live external APIs (Open-Meteo, NASA POWER, ISRIC SoilGrids,
Agmarknet/data.gov.in, ExchangeRate-API) and the platform database, and synthesizes
structured, farmer-friendly, multilingual responses via Google Gemini (with an accurate
live-data-grounded multilingual fallback synthesizer when Gemini is unavailable).
"""

import asyncio
from datetime import datetime, timezone
import re
from typing import Any, Optional

from india_markets import (
    INDIA_COMMODITIES,
    INDIA_STATES_MARKETS,
    build_india_market_rows,
    resolve_state_district,
)
from live_apis import (
    fetch_agmarknet_prices,
    fetch_live_fx_rates,
    fetch_live_soil_telemetry,
    fetch_live_weather,
    fetch_nasa_agro_summary,
)

# Common crop aliases (English + Telugu/Hindi transliterations & scripts)
_CROP_ALIASES: dict[str, str] = {
    "rice": "Paddy (Rice)",
    "paddy": "Paddy (Rice)",
    "basmati": "Basmati Rice",
    "వరి": "Paddy (Rice)",
    "धान": "Paddy (Rice)",
    "wheat": "Wheat",
    "గోధుమ": "Wheat",
    "गेहूं": "Wheat",
    "maize": "Maize (Corn)",
    "corn": "Maize (Corn)",
    "మొక్కజొన్న": "Maize (Corn)",
    "मक्का": "Maize (Corn)",
    "cotton": "Cotton",
    "పత్తి": "Cotton",
    "कपास": "Cotton",
    "chilli": "Chilli (Dry Red)",
    "chili": "Chilli (Dry Red)",
    "mirchi": "Chilli (Dry Red)",
    "మిర్చి": "Chilli (Dry Red)",
    "मिर्च": "Chilli (Dry Red)",
    "turmeric": "Turmeric",
    "పసుపు": "Turmeric",
    "हल्दी": "Turmeric",
    "tomato": "Tomato",
    "టమాట": "Tomato",
    "टमाटर": "Tomato",
    "onion": "Onion",
    "ఉల్లి": "Onion",
    "प्याज": "Onion",
    "potato": "Potato",
    "బంగాళదుంప": "Potato",
    "आलू": "Potato",
    "soybean": "Soybean",
    "soya": "Soybean",
    "सोयाबीन": "Soybean",
    "groundnut": "Groundnut",
    "peanut": "Groundnut",
    "వేరుశనగ": "Groundnut",
    "मूंगफली": "Groundnut",
    "sugarcane": "Sugarcane",
    "చెరకు": "Sugarcane",
    "गन्ना": "Sugarcane",
    "mustard": "Mustard",
    "सरसों": "Mustard",
    "tur": "Tur / Red Gram (Arhar)",
    "arhar": "Tur / Red Gram (Arhar)",
    "red gram": "Tur / Red Gram (Arhar)",
    "కందులు": "Tur / Red Gram (Arhar)",
    "moong": "Moong (Green Gram)",
    "green gram": "Moong (Green Gram)",
    "urad": "Urad (Black Gram)",
    "black gram": "Urad (Black Gram)",
    "chana": "Chana (Bengal Gram)",
    "bengal gram": "Chana (Bengal Gram)",
    "mango": "Mango",
    "banana": "Banana",
    "grapes": "Grapes",
    "apple": "Apple",
    "pomegranate": "Pomegranate",
    "ginger": "Ginger (Fresh)",
    "garlic": "Garlic",
    "pepper": "Black Pepper",
    "cumin": "Cumin (Jeera)",
    "jeera": "Cumin (Jeera)",
    "coriander": "Coriander",
}

# Popular extra cities for weather/location extraction (handles typos like "kadapa"/"cuddapah")
_EXTRA_LOCATIONS = [
    "kadapa", "cuddapah", "anantapur", "chittoor", "nellore", "ongole", "prakasam",
    "eluru", "srikakulam", "vizianagaram", "adoni", "nandyal", "machilipatnam",
    "adilabad", "nizamabad", "mahabubnagar", "siddipet", "kothagudem", "medak",
    "nalgonda", "suryapet", "mancherial", "jagtial", "wanaparthy", "gadwal",
    "nagpur", "nashik", "solapur", "kolhapur", "akola", "amravati", "satara",
    "bengaluru", "bangalore", "mysuru", "mysore", "hubballi", "mangaluru", "bellary",
    "chennai", "coimbatore", "madurai", "salem", "erode", "trichy", "tirunelveli",
    "ludhiana", "amritsar", "patiala", "bathinda", "jalandhar", "karnal", "hisar",
    "lucknow", "kanpur", "varanasi", "agra", "meerut", "prayagraj", "bareilly",
    "indore", "bhopal", "ujjain", "jabalpur", "gwalior", "neemuch", "ratlam",
    "ahmedabad", "rajkot", "surat", "vadodara", "unjha", "junagadh", "bhavnagar",
    "jaipur", "kota", "jodhpur", "alwar", "bikaner", "udaipur", "ajmer",
    "kolkata", "siliguri", "patna", "gaya", "bhagalpur", "bhubaneswar", "cuttack",
    "kochi", "kozhikode", "thrissur", "guwahati", "raipur", "ranchi", "dehradun",
    "shimla", "srinagar", "jammu", "delhi", "hyderabad", "warangal", "guntur",
    "vijayawada", "kurnool", "visakhapatnam", "tirupati", "khammam", "karimnagar",
    "nairobi", "sorriso", "ames", "london", "sydney", "toronto",
]

# Simple reference crop agronomy table for recommendations, costs & irrigation
_CROP_AGRONOMY: list[dict[str, Any]] = [
    {"crop": "Paddy (Rice)", "water": "High", "days": 120, "soil": ["loamy", "clay", "alluvial"], "cost_per_acre": 22000, "yield_q_acre": 24, "season": "Kharif / Rabi"},
    {"crop": "Cotton", "water": "Moderate", "days": 150, "soil": ["black", "loamy", "clay"], "cost_per_acre": 26000, "yield_q_acre": 9, "season": "Kharif"},
    {"crop": "Maize (Corn)", "water": "Moderate", "days": 100, "soil": ["loamy", "sandy", "red"], "cost_per_acre": 16000, "yield_q_acre": 22, "season": "Kharif / Rabi"},
    {"crop": "Groundnut", "water": "Low-Moderate", "days": 110, "soil": ["sandy", "red", "loamy"], "cost_per_acre": 18000, "yield_q_acre": 9, "season": "Kharif / Rabi"},
    {"crop": "Tur / Red Gram (Arhar)", "water": "Low", "days": 160, "soil": ["red", "black", "loamy"], "cost_per_acre": 14000, "yield_q_acre": 6, "season": "Kharif"},
    {"crop": "Chana (Bengal Gram)", "water": "Low", "days": 105, "soil": ["black", "loamy", "clay"], "cost_per_acre": 13500, "yield_q_acre": 7, "season": "Rabi"},
    {"crop": "Soybean", "water": "Moderate", "days": 95, "soil": ["black", "loamy"], "cost_per_acre": 15000, "yield_q_acre": 9, "season": "Kharif"},
    {"crop": "Wheat", "water": "Moderate", "days": 120, "soil": ["loamy", "alluvial", "clay"], "cost_per_acre": 16500, "yield_q_acre": 18, "season": "Rabi"},
    {"crop": "Chilli (Dry Red)", "water": "Moderate", "days": 165, "soil": ["black", "red", "loamy"], "cost_per_acre": 38000, "yield_q_acre": 12, "season": "Kharif / Rabi"},
    {"crop": "Turmeric", "water": "Moderate-High", "days": 240, "soil": ["red", "loamy", "alluvial"], "cost_per_acre": 45000, "yield_q_acre": 22, "season": "Kharif"},
]


def _extract_location(text: str, user_state: str, user_district: str, user_country: str) -> tuple[str, str, str]:
    """Extract (location_query, state_hint, district_hint) from prompt text or farmer profile."""
    low = (text or "").lower()

    # Check Indian states first
    found_state = ""
    for st in INDIA_STATES_MARKETS:
        if st.lower() in low:
            found_state = st
            break

    # Check known districts from catalog
    for st, entries in INDIA_STATES_MARKETS.items():
        for dist, _market, _f in entries:
            if re.search(rf"\b{re.escape(dist.lower())}\b", low):
                return f"{dist}, India", st, dist

    # Check extra cities (e.g. Kadapa, Anantapur, etc.)
    for city in _EXTRA_LOCATIONS:
        if re.search(rf"\b{re.escape(city)}\b", low):
            norm = "Kadapa" if city == "cuddapah" else city.title()
            st_hint = found_state or (user_state or "")
            country_suffix = "" if city in ("nairobi", "sorriso", "ames", "london", "sydney", "toronto") else ", India"
            return f"{norm}{country_suffix}", st_hint, norm

    # Fallback to user profile location
    fallback_loc = ", ".join(p for p in [user_district, user_state, user_country] if p) or "Warangal, India"
    return fallback_loc, user_state or "", user_district or ""


def _extract_crops(text: str) -> list[str]:
    low = (text or "").lower()
    matched: list[str] = []
    for alias, canonical in _CROP_ALIASES.items():
        if alias in low and canonical not in matched:
            matched.append(canonical)
    return matched[:4]


def _extract_acres(text: str) -> Optional[float]:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:acre|acres|ఎకరా|ఎకరాలు|एकड़)", (text or "").lower())
    if m:
        return max(0.25, min(1000.0, float(m.group(1))))
    m2 = re.search(r"(\d+(?:\.\d+)?)\s*(?:hectare|hectares|ha\b|హెక్టార్|हेक्टेयर)", (text or "").lower())
    if m2:
        return round(max(0.25, min(1000.0, float(m2.group(1)) * 2.471)), 1)
    return None


def detect_intents(text: str, has_image: bool = False) -> set[str]:
    """Detect all relevant agricultural tool intents from the farmer's prompt."""
    low = (text or "").lower()
    intents: set[str] = set()

    if has_image or any(k in low for k in [
        "disease", "leaf", "leaves", "spot", "yellow", "blight", "pest", "fungus", "rot", "wilt",
        "insect", "worm", "aphid", "rust", "symptom", "scan", "sick", "virus",
        "వ్యాధి", "ఆకు", "తెగులు", "పురుగు", "रोग", "पत्ती", "कीट", "पीला",
    ]):
        intents.add("disease")
        intents.add("pest_risk")

    if any(k in low for k in [
        "weather", "wheater", "wether", "rain", "forecast", "temp", "temperature", "wind",
        "humidity", "storm", "heat", "drought", "climate", "monsoon", "tomorrow", "today", "spray",
        "వాతావరణం", "వర్షం", "ఎండ", "గాలి", "मौसम", "बारिश", "तापमान", "हवा",
    ]):
        intents.add("weather")

    if any(k in low for k in [
        "price", "market", "mandi", "rate", "msp", "sell", "buyer", "cost", "quintal", "apmc", "agmarknet", "enam",
        "ధర", "మార్కెట్", "మండి", "అమ్మ", "भाव", "मंडी", "बाज़ार", "बेच",
    ]):
        intents.add("market")

    if any(k in low for k in [
        "recommend", "which crop", "what crop", "grow", "plant", "best crop", "suitable crop", "acre", "hectare",
        "ఏ పంట", "పంట సూచన", "कौन सी फसल", "फसल उगा", "सुझाव",
    ]):
        intents.add("recommend")
        intents.add("weather")
        intents.add("market")
        intents.add("soil")

    if any(k in low for k in [
        "soil", "ph", "npk", "nitrogen", "phosphorus", "potassium", "organic carbon", "fertility", "salinity", "moisture",
        "నేల", "మట్టి", "मिट्टी", "खाद", "उर्वरक",
    ]):
        intents.add("soil")

    if any(k in low for k in [
        "fertilizer", "fertiliser", "urea", "dap", "potash", "dosage", "dose", "nutrient", "irrigate", "irrigation", "water",
        "ఎరువు", "నీరు", "నీటిపారుదల", "यूरिया", "सिंचाई", "पानी", "उर्वरक",
    ]):
        intents.add("fertilizer_irrigation")
        intents.add("weather")

    if any(k in low for k in [
        "yield", "harvest", "production", "ton", "output", "profit", "expense", "revenue", "income", "budget", "roi", "earn",
        "దిగుబడి", "లాభం", "ఖర్చు", "ఆదాయం", "उपज", "लाभ", "मुनाफा", "खर्च", "पैदावार",
    ]):
        intents.add("yield_profit")
        intents.add("market")

    if any(k in low for k in [
        "scheme", "subsidy", "loan", "pm-kisan", "pm kisan", "kcc", "insurance", "fasal bima", "government", "govt", "rythu bandhu",
        "పథకం", "సబ్సిడీ", "రుణం", "योजना", "सब्सिडी", "लोन", "बीमा", "सरकारी",
    ]):
        intents.add("schemes")

    if any(k in low for k in [
        "pest", "risk", "alert", "warning", "outbreak", "prevent",
        "తెగులు", "హెచ్చరిక", "कीट", "खतरा", "चेतावनी",
    ]):
        intents.add("pest_risk")
        intents.add("weather")

    if not intents:
        # Broad overview / greeting -> include farm status + live weather + market snapshot
        intents.update({"weather", "market", "profile"})

    return intents


def _compute_pest_risk(wx: Optional[dict]) -> dict[str, Any]:
    if not wx:
        return {"level": "Unknown", "score": 0, "factors": ["Weather telemetry unavailable"]}
    rh = float(wx.get("humidity_pct") or 55)
    temp = float(wx.get("temp_c") or 27)
    rain_p = float(wx.get("rain_chance_pct") or 10)
    factors = []
    score = 20
    if rh >= 75:
        score += 35
        factors.append(f"High humidity ({int(rh)}%) favors fungal blight & mildew")
    elif rh >= 60:
        score += 18
        factors.append(f"Moderate humidity ({int(rh)}%) warrants leaf scouting")
    if 22 <= temp <= 32:
        score += 20
        factors.append(f"Warm temperature ({int(temp)}°C) supports sucking pests & caterpillars")
    elif temp >= 36:
        score += 15
        factors.append(f"Heat stress ({int(temp)}°C) increases mite/thrips risk")
    if rain_p >= 50:
        score += 20
        factors.append(f"Rain chance ({int(rain_p)}%) can spread leaf spot and collar rot")

    score = min(95, score)
    level = "High" if score >= 70 else "Moderate" if score >= 45 else "Low"
    return {
        "level": level,
        "score": score,
        "factors": factors or ["Conditions are relatively calm for field health"],
        "disclaimer": "Risk forecast based on weather telemetry — not a confirmed infestation.",
    }


async def run_orchestrated_tools(
    prompt: str,
    user_state: str,
    user_district: str,
    user_country: str,
    crops: list,
    soil_sample: Optional[object],
    schemes: list,
    scans: list,
    activities: list,
    knowledge_articles: list,
    has_image: bool = False,
) -> dict[str, Any]:
    """Execute specialized agricultural tools in parallel based on detected intent(s)."""
    intents = detect_intents(prompt, has_image=has_image)
    loc_query, state_hint, dist_hint = _extract_location(prompt, user_state, user_district, user_country)
    mentioned_crops = _extract_crops(prompt)
    acres = _extract_acres(prompt) or 1.0

    tools_used: list[str] = []
    sources: list[dict[str, str]] = []
    results: dict[str, Any] = {
        "location_query": loc_query,
        "mentioned_crops": mentioned_crops,
        "acres": acres,
        "intents": sorted(intents),
    }
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Schedule parallel live API calls for weather, NASA agro, soil telemetry, market prices & FX
    coros: dict[str, Any] = {}
    if intents & {"weather", "pest_risk", "fertilizer_irrigation", "recommend", "yield_profit"}:
        coros["weather"] = fetch_live_weather(loc_query)
    if intents & {"soil", "recommend", "fertilizer_irrigation"}:
        coros["soil_live"] = fetch_live_soil_telemetry(loc_query)
    if intents & {"market", "recommend", "yield_profit"}:
        coros["fx"] = fetch_live_fx_rates()
        st_resolved, dist_resolved = resolve_state_district(
            state=state_hint,
            district=dist_hint,
            user_state=user_state,
            user_district=user_district,
        )
        results["market_state"] = st_resolved
        results["market_district"] = dist_resolved
        coros["agmarknet"] = fetch_agmarknet_prices(
            state="" if st_resolved == "All India" else st_resolved,
            district=dist_resolved,
            commodity=mentioned_crops[0] if len(mentioned_crops) == 1 else "",
            limit=30,
        )

    fetched: dict[str, Any] = {}
    if coros:
        keys = list(coros.keys())
        values = await asyncio.gather(*coros.values(), return_exceptions=True)
        for k, v in zip(keys, values):
            fetched[k] = None if isinstance(v, Exception) else v

    # 1. Weather Analysis Tool (+ NASA POWER agro summary)
    live_wx = fetched.get("weather")
    if live_wx:
        tools_used.append("weather_analysis_tool")
        sources.append({"name": "Open-Meteo Live", "updated_at": live_wx.get("updated_at") or now_iso})
        try:
            coords = live_wx.get("coordinates") or {}
            if coords.get("lat") is not None and coords.get("lon") is not None and (intents & {"recommend", "yield_profit", "weather"}):
                nasa = await fetch_nasa_agro_summary(coords["lat"], coords["lon"])
                if nasa:
                    live_wx["agro"] = nasa
                    sources.append({"name": "NASA POWER Agroclimatology", "updated_at": now_iso})
        except Exception:
            pass
        results["weather"] = live_wx

    # 2. Soil Analysis Tool (DB sample + ISRIC SoilGrids / Open-Meteo Soil)
    soil_live = fetched.get("soil_live")
    if intents & {"soil", "recommend", "fertilizer_irrigation"}:
        tools_used.append("soil_analysis_tool")
        if soil_live:
            sources.append({"name": soil_live.get("source") or "Open-Meteo Soil", "updated_at": soil_live.get("updated_at") or now_iso})
        results["soil"] = {
            "sample": (
                {
                    "field_name": soil_sample.field_name,
                    "soil_type": soil_sample.soil_type,
                    "ph_level": soil_sample.ph_level,
                    "nitrogen_mg_kg": soil_sample.nitrogen_mg_kg,
                    "phosphorus_mg_kg": soil_sample.phosphorus_mg_kg,
                    "potassium_mg_kg": soil_sample.potassium_mg_kg,
                    "moisture_pct": soil_sample.moisture_pct,
                    "overall_score": soil_sample.overall_score,
                    "condition_label": soil_sample.condition_label,
                    "tested_date": soil_sample.tested_date,
                }
                if soil_sample
                else None
            ),
            "live_telemetry": soil_live,
        }

    # 3. Crop Price & Market Comparison Tool
    if intents & {"market", "recommend", "yield_profit"}:
        tools_used.append("crop_price_tool")
        live_mandi = fetched.get("agmarknet")
        st_res = results.get("market_state") or "Telangana"
        dist_res = results.get("market_district") or ""
        if live_mandi:
            m_rows = live_mandi
            m_source = "Agmarknet Live (data.gov.in)"
        else:
            m_rows = build_india_market_rows(
                state=st_res,
                district=dist_res,
                search=mentioned_crops[0] if len(mentioned_crops) == 1 else "",
            )
            if not m_rows:
                m_rows = build_india_market_rows(state=st_res, district=dist_res)
            m_source = "All-India APMC Reference Feed"
        if mentioned_crops:
            filtered = [r for r in m_rows if any(mc.lower() in r["crop_name"].lower() or r["crop_name"].lower() in mc.lower() for mc in mentioned_crops)]
            if filtered:
                m_rows = filtered
        results["markets"] = {
            "source": m_source,
            "state": st_res,
            "district": dist_res,
            "rows": m_rows[:8],
            "fx_source": (fetched.get("fx") or {}).get("source", "INR Reference"),
        }
        sources.append({"name": m_source, "updated_at": now_iso})
        if fetched.get("fx"):
            sources.append({"name": fetched["fx"]["source"], "updated_at": fetched["fx"].get("updated_at") or now_iso})

    # 4. Crop Recommendation Tool
    if "recommend" in intents:
        tools_used.append("crop_recommendation_tool")
        soil_type_str = (getattr(soil_sample, "soil_type", "") or "").lower()
        temp = float((live_wx or {}).get("temp_c") or 28)
        price_lookup = {r["crop_name"]: r["price_per_quintal"] for r in (results.get("markets", {}).get("rows") or [])}
        all_ref_prices = {name: base for name, _c, _v, _g, base, _msp, _sp in INDIA_COMMODITIES}
        ranked = []
        for item in _CROP_AGRONOMY:
            score = 70
            reasons = []
            if any(st_k in soil_type_str for st_k in item["soil"]):
                score += 14
                reasons.append(f"matches {soil_sample.soil_type}")
            elif not soil_type_str:
                score += 6
            if 18 <= temp <= 35:
                score += 10
                reasons.append(f"fits current {int(temp)}°C climate")
            modal = price_lookup.get(item["crop"], all_ref_prices.get(item["crop"], 2500))
            rev_per_acre = round(item["yield_q_acre"] * modal)
            net_per_acre = rev_per_acre - item["cost_per_acre"]
            if net_per_acre > 20000:
                score += 6
                reasons.append("strong market margin")
            ranked.append({
                "crop": item["crop"],
                "suitability_score": min(96, score),
                "water_need": item["water"],
                "duration_days": item["days"],
                "season": item["season"],
                "est_cost_inr": round(item["cost_per_acre"] * acres),
                "est_revenue_inr": round(rev_per_acre * acres),
                "est_profit_inr": round(net_per_acre * acres),
                "modal_price_inr_q": round(modal),
                "why": ", ".join(reasons) or "balanced regional adaptability",
            })
        ranked.sort(key=lambda x: (x["suitability_score"], x["est_profit_inr"]), reverse=True)
        results["recommendations"] = {
            "acres": acres,
            "missing_info": "soil type & irrigation source" if not soil_sample else "",
            "top_crops": ranked[:4],
        }

    # 5. Yield & Profit Calculator Tool
    if "yield_profit" in intents:
        tools_used.append("profit_calculator_tool")
        target_crop = mentioned_crops[0] if mentioned_crops else (crops[0].name if crops else "Paddy (Rice)")
        base_agro = next((x for x in _CROP_AGRONOMY if x["crop"].lower() in target_crop.lower() or target_crop.lower() in x["crop"].lower()), _CROP_AGRONOMY[0])
        price_map = {r["crop_name"]: r["price_per_quintal"] for r in (results.get("markets", {}).get("rows") or [])}
        modal = price_map.get(base_agro["crop"], next((b for n, _c, _v, _g, b, _m, _s in INDIA_COMMODITIES if n == base_agro["crop"]), 2500))
        yield_factor = float(((live_wx or {}).get("agro") or {}).get("yield_factor") or 1.0)
        est_prod_q = round(base_agro["yield_q_acre"] * acres * yield_factor, 1)
        total_cost = round(base_agro["cost_per_acre"] * acres)
        est_rev = round(est_prod_q * modal)
        breakeven = round(total_cost / max(est_prod_q, 0.1))
        results["profit_estimate"] = {
            "crop": base_agro["crop"],
            "acres": acres,
            "yield_factor": yield_factor,
            "estimated_production_q": est_prod_q,
            "modal_price_inr_q": round(modal),
            "estimated_cost_inr": total_cost,
            "estimated_revenue_inr": est_rev,
            "estimated_profit_inr": est_rev - total_cost,
            "break_even_inr_q": breakeven,
        }

    # 6. Fertilizer & Irrigation Advisor Tool
    if "fertilizer_irrigation" in intents:
        tools_used.append("fertilizer_irrigation_tool")
        rain_p = int((live_wx or {}).get("rain_chance_pct") or 0)
        et0 = float((live_wx or {}).get("et0_mm") or 3.8)
        wind = float((live_wx or {}).get("wind_kmh") or 8)
        results["irrigation_fertilizer"] = {
            "irrigate_today": rain_p < 50,
            "recommended_window": "Delay irrigation (rain likely)" if rain_p >= 50 else "5:30 PM – 7:00 PM (low evaporation)",
            "spray_safe": rain_p < 40 and wind < 16,
            "et0_mm_day": et0,
            "fertilizer_tip": (
                "Postpone top-dressing urea/fertilizer until after expected rain to avoid runoff."
                if rain_p >= 55
                else "Apply balanced NPK based on soil test results in cool evening hours."
            ),
        }

    # 7. Pest & Disease Risk Tool
    if "pest_risk" in intents:
        tools_used.append("pest_risk_tool")
        results["pest_risk"] = _compute_pest_risk(live_wx)

    # 8. Disease Scans Tool
    if "disease" in intents and scans:
        tools_used.append("disease_detection_tool")
        results["recent_scans"] = [
            {
                "crop_type": s.crop_type,
                "disease_name": s.disease_name,
                "severity": s.severity,
                "confidence_pct": s.confidence_pct,
                "treatment": s.treatment,
            }
            for s in scans[:3]
        ]

    # 9. Government Scheme Tool
    if "schemes" in intents:
        tools_used.append("government_scheme_tool")
        results["schemes"] = [
            {
                "title": s.title,
                "benefit_summary": s.benefit_summary,
                "eligibility": getattr(s, "eligibility", ""),
            }
            for s in schemes[:5]
        ]
        sources.append({"name": "Rythu Mitra Official Schemes DB", "updated_at": now_iso})

    # 10. Knowledge Search Tool
    if knowledge_articles:
        q_words = [w for w in re.findall(r"[a-zA-Z]{4,}", (prompt or "").lower())]
        hits = []
        for a in knowledge_articles:
            hay = f"{a.title} {getattr(a, 'summary', '')} {getattr(a, 'category', '')}".lower()
            if any(w in hay for w in q_words):
                hits.append({"title": a.title, "summary": getattr(a, "summary", "")})
        if hits:
            tools_used.append("agricultural_knowledge_search_tool")
            results["knowledge_hits"] = hits[:3]

    # 11. Farmer Profile & Context Tool
    if crops or activities:
        tools_used.append("farmer_profile_tool")

    # Deduplicate sources while preserving order
    seen = set()
    uniq_sources = []
    for s in sources:
        if s["name"] not in seen:
            seen.add(s["name"])
            uniq_sources.append(s)

    return {
        "tools_used": tools_used,
        "sources": uniq_sources,
        "data": results,
    }


def _lang_bucket(language: str) -> str:
    low = (language or "").lower()
    if "తెలుగు" in (language or "") or "telugu" in low:
        return "te"
    if "हिन्दी" in (language or "") or "hindi" in low:
        return "hi"
    if "தமிழ்" in (language or "") or "tamil" in low:
        return "ta"
    if "ಕನ್ನಡ" in (language or "") or "kannada" in low:
        return "kn"
    if "मराठी" in (language or "") or "marathi" in low:
        return "mr"
    if "kiswahili" in low or "swahili" in low:
        return "sw"
    return "en"


def synthesize_grounded_reply(
    prompt: str,
    user_name: str,
    language: str,
    orchestration: dict[str, Any],
    crops: list,
    image_label: str = "",
) -> str:
    """Produce a real, live-data-grounded multilingual advisory when Gemini is unavailable."""
    lang = _lang_bucket(language)
    data = orchestration.get("data") or {}
    sources = orchestration.get("sources") or []
    src_line = ", ".join(s["name"] for s in sources) if sources else "Rythu Mitra Farm DB"

    lines: list[str] = []

    if image_label:
        if lang == "te":
            lines.append(f"📷 ఫోటో అందింది ({image_label}). పూర్తి లైవ్ విజన్ విశ్లేషణ కోసం Vercel‌లో GEMINI_API_KEY సెట్ చేయండి. ప్రస్తుత డేటా ఆధారంగా సూచనలు:")
        elif lang == "hi":
            lines.append(f"📷 फोटो प्राप्त हुआ ({image_label})। लाइव जेमिनी विज़न विश्लेषण के लिए Vercel में GEMINI_API_KEY सेट करें। वर्तमान डेटा के आधार पर सलाह:")
        else:
            lines.append(f"📷 Photo received ({image_label}). Enable GEMINI_API_KEY for full vision diagnosis. Based on live farm telemetry:")

    # Weather section
    wx = data.get("weather")
    if wx:
        loc = wx.get("location")
        t = wx.get("temp_c")
        cond = wx.get("condition")
        rh = wx.get("humidity_pct")
        wind = wx.get("wind_kmh")
        rain_p = wx.get("rain_chance_pct")
        rain_mm = wx.get("rain_mm")
        sm = wx.get("soil_moisture_pct")
        et0 = wx.get("et0_mm")
        adv = wx.get("advisory_title")
        if lang == "te":
            lines.append(f"🌤️ **వాతావరణ నివేదిక ({loc}):** {t}°C, {cond}")
            lines.append(f"• తేమ: {rh}% | గాలి: {wind} km/h | వర్ష సూచన: {rain_p}% ({rain_mm})")
            lines.append(f"• నేల తేమ: {sm}% | ET0 బాష్పీభవనం: {et0} mm/day")
            if adv:
                lines.append(f"• సూచన: {wx.get('advisory_body') or adv}")
        elif lang == "hi":
            lines.append(f"🌤️ **मौसम रिपोर्ट ({loc}):** {t}°C, {cond}")
            lines.append(f"• नमी: {rh}% | हवा: {wind} km/h | बारिश की संभावना: {rain_p}% ({rain_mm})")
            lines.append(f"• मिट्टी नमी: {sm}% | ET0 वाष्पीकरण: {et0} mm/day")
            if adv:
                lines.append(f"• सलाह: {wx.get('advisory_body') or adv}")
        else:
            lines.append(f"🌤️ **Live Weather ({loc}):** {t}°C, {cond}")
            lines.append(f"• Humidity: {rh}% | Wind: {wind} km/h | Rain chance: {rain_p}% ({rain_mm})")
            lines.append(f"• Soil moisture: {sm}% | ET0: {et0} mm/day")
            if adv:
                lines.append(f"• Action: {adv} — {wx.get('advisory_body')}")

    # Crop recommendations
    rec = data.get("recommendations")
    if rec and rec.get("top_crops"):
        ac = rec.get("acres", 1.0)
        if lang == "te":
            lines.append(f"\n🌱 **{ac} ఎకరాలకు సూచించిన పంటలు:**")
            for c in rec["top_crops"][:3]:
                lines.append(f"• **{c['crop']}** (సరిపోలిక {c['suitability_score']}%) — నీరు: {c['water_need']}, కాలం: {c['duration_days']} రోజులు, అంచనా లాభం: ₹{c['est_profit_inr']:,}")
        elif lang == "hi":
            lines.append(f"\n🌱 **{ac} एकड़ के लिए अनुशंसित फसलें:**")
            for c in rec["top_crops"][:3]:
                lines.append(f"• **{c['crop']}** (उपयुक्तता {c['suitability_score']}%) — पानी: {c['water_need']}, अवधि: {c['duration_days']} दिन, अनुमानित लाभ: ₹{c['est_profit_inr']:,}")
        else:
            lines.append(f"\n🌱 **Top Crop Options for {ac} acres:**")
            for c in rec["top_crops"][:3]:
                lines.append(f"• **{c['crop']}** ({c['suitability_score']}% match) — Water: {c['water_need']}, Duration: {c['duration_days']}d, Est. Profit: ₹{c['est_profit_inr']:,} ({c['why']})")
        if rec.get("missing_info"):
            if lang == "te":
                lines.append(f"ℹ️ మరింత ఖచ్చితమైన సలహా కోసం మీ **{rec['missing_info']}** తెలియజేయండి.")
            elif lang == "hi":
                lines.append(f"ℹ️ और सटीक सलाह के लिए अपनी **{rec['missing_info']}** बताएं।")
            else:
                lines.append(f"ℹ️ Share your **{rec['missing_info']}** to refine this ranking.")

    # Markets
    mkts = data.get("markets")
    if mkts and mkts.get("rows") and ("market" in (data.get("intents") or []) or not wx):
        rows = mkts["rows"][:4]
        loc_lbl = f"{mkts['district']}, {mkts['state']}" if mkts.get("district") else mkts.get("state")
        if lang == "te":
            lines.append(f"\n📈 **మార్కెట్ ధరలు ({loc_lbl}):**")
            for r in rows:
                msp_txt = f" | MSP: ₹{int(r['msp']):,}" if r.get("msp") else ""
                lines.append(f"• **{r['crop_name']}** ({r['market_name']}): మోడల్ ₹{int(r['price_per_quintal']):,}/q (₹{int(r['min_price']):,}–₹{int(r['max_price']):,}){msp_txt}")
        elif lang == "hi":
            lines.append(f"\n📈 **मंडी भाव ({loc_lbl}):**")
            for r in rows:
                msp_txt = f" | MSP: ₹{int(r['msp']):,}" if r.get("msp") else ""
                lines.append(f"• **{r['crop_name']}** ({r['market_name']}): मॉडल ₹{int(r['price_per_quintal']):,}/q (₹{int(r['min_price']):,}–₹{int(r['max_price']):,}){msp_txt}")
        else:
            lines.append(f"\n📈 **Market Prices ({loc_lbl} · {mkts['source']}):**")
            for r in rows:
                msp_txt = f" | MSP ₹{int(r['msp']):,}" if r.get("msp") else ""
                lines.append(f"• **{r['crop_name']}** ({r['market_name']}): ₹{int(r['price_per_quintal']):,}/q (range ₹{int(r['min_price']):,}–₹{int(r['max_price']):,}){msp_txt}")

    # Profit estimate
    prof = data.get("profit_estimate")
    if prof:
        if lang == "te":
            lines.append(f"\n💰 **లాభ అంచనా ({prof['crop']}, {prof['acres']} ఎకరాలు):** ఖర్చు ₹{prof['estimated_cost_inr']:,} | ఆదాయం ₹{prof['estimated_revenue_inr']:,} | నికర లాభం ₹{prof['estimated_profit_inr']:,} | బ్రేక్-ఈవెన్ ₹{prof['break_even_inr_q']:,}/q")
        elif lang == "hi":
            lines.append(f"\n💰 **लाभ अनुमान ({prof['crop']}, {prof['acres']} एकड़):** लागत ₹{prof['estimated_cost_inr']:,} | आय ₹{prof['estimated_revenue_inr']:,} | शुद्ध लाभ ₹{prof['estimated_profit_inr']:,} | ब्रेक-ईवन ₹{prof['break_even_inr_q']:,}/q")
        else:
            lines.append(f"\n💰 **Profit Estimate ({prof['crop']}, {prof['acres']} ac):** Est. Yield {prof['estimated_production_q']} q | Cost ₹{prof['estimated_cost_inr']:,} | Revenue ₹{prof['estimated_revenue_inr']:,} | Net ₹{prof['estimated_profit_inr']:,} | Break-even ₹{prof['break_even_inr_q']:,}/q")

    # Fertilizer / Irrigation
    fi = data.get("irrigation_fertilizer")
    if fi:
        if lang == "te":
            lines.append(f"\n💧 **నీటిపారుదల & ఎరువులు:** {fi['fertilizer_tip']}")
        elif lang == "hi":
            lines.append(f"\n💧 **सिंचाई और खाद:** {fi['fertilizer_tip']}")
        else:
            lines.append(f"\n💧 **Irrigation & Fertilizer:** Window: {fi['recommended_window']}. Spray safe: {'Yes' if fi['spray_safe'] else 'No'}. {fi['fertilizer_tip']}")

    # Pest risk
    pr = data.get("pest_risk")
    if pr and pr.get("level") != "Unknown":
        if lang == "te":
            lines.append(f"\n🛡️ **తెగుళ్ల ప్రమాద అంచనా ({pr['level']} · {pr['score']}/100):** {pr['disclaimer']}")
        elif lang == "hi":
            lines.append(f"\n🛡️ **कीट जोखिम पूर्वानुमान ({pr['level']} · {pr['score']}/100):** {pr['disclaimer']}")
        else:
            lines.append(f"\n🛡️ **Pest/Disease Risk ({pr['level']} · {pr['score']}/100):** {'; '.join(pr['factors'])}. ({pr['disclaimer']})")

    # Schemes
    schemes = data.get("schemes")
    if schemes:
        if lang == "te":
            lines.append("\n🏛️ **ప్రభుత్వ పథకాలు:**")
        elif lang == "hi":
            lines.append("\n🏛️ **सरकारी योजनाएं:**")
        else:
            lines.append("\n🏛️ **Relevant Government Schemes:**")
        for s in schemes[:4]:
            lines.append(f"• **{s['title']}** — {s['benefit_summary']}")

    if not lines:
        if lang == "te":
            lines.append(f"నమస్కారం {user_name}. వాతావరణం, మార్కెట్ ధరలు, పంట సూచనలు, నేల ఆరోగ్యం, వ్యాధులు లేదా ప్రభుత్వ పథకాల గురించి అడగండి.")
        elif lang == "hi":
            lines.append(f"नमस्ते {user_name}। मौसम, मंडी भाव, फसल सुझाव, मिट्टी स्वास्थ्य, रोग या सरकारी योजनाओं के बारे में पूछें।")
        else:
            lines.append(f"Hello {user_name}. Ask me about live weather, APMC market prices, crop recommendations, soil NPK, diseases, profit estimates, or government schemes.")

    if lang == "te":
        lines.append(f"\n📌 డేటా వనరులు: {src_line}")
    elif lang == "hi":
        lines.append(f"\n📌 डेटा स्रोत: {src_line}")
    else:
        lines.append(f"\n📌 Sources: {src_line}")

    return "\n".join(lines)
