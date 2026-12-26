"""Live external agricultural, weather, soil, and market API integrations.

Uses free zero-key public/government APIs (Open-Meteo, NASA POWER, ISRIC SoilGrids,
ExchangeRate-API / Frankfurter) plus optional DATA_GOV_IN_API_KEY for Indian Agmarknet
mandi prices, with bounded in-memory TTL caching and deterministic offline fallback.
"""

from datetime import datetime, timedelta, timezone
import os
import time
from typing import Any, Optional

import httpx

_CACHE: dict[str, tuple[float, Any]] = {}
_TIMEOUT = 4.5

KNOWN_COORDS: dict[str, tuple[float, float, str]] = {
    "warangal, india": (17.9689, 79.5941, "Warangal, India"),
    "warangal": (17.9689, 79.5941, "Warangal, India"),
    "karimnagar, india": (18.4386, 79.1288, "Karimnagar, India"),
    "karimnagar": (18.4386, 79.1288, "Karimnagar, India"),
    "hyderabad, india": (17.3850, 78.4867, "Hyderabad, India"),
    "hyderabad": (17.3850, 78.4867, "Hyderabad, India"),
    "nalgonda, india": (17.0575, 79.2690, "Nalgonda, India"),
    "hanamkonda, india": (18.0072, 79.5584, "Hanamkonda, India"),
    "nairobi, kenya": (-1.2921, 36.8219, "Nairobi, Kenya"),
    "sorriso, brazil": (-12.5425, -55.7211, "Sorriso, Brazil"),
    "ames, united states": (42.0308, -93.6319, "Ames, United States"),
}

_WMO_LABELS: dict[int, tuple[str, str]] = {
    0: ("Clear skies", "spark"),
    1: ("Mainly clear", "spark"),
    2: ("Partly cloudy", "spark"),
    3: ("Overcast", "cloud"),
    45: ("Morning fog", "cloud"),
    48: ("Depositing rime fog", "cloud"),
    51: ("Light drizzle", "cloud"),
    53: ("Moderate drizzle", "cloud"),
    55: ("Dense drizzle", "cloud"),
    61: ("Light rain", "cloud"),
    63: ("Moderate rain", "cloud"),
    65: ("Heavy rain", "cloud"),
    80: ("Rain showers", "cloud"),
    81: ("Moderate showers", "cloud"),
    82: ("Heavy showers", "cloud"),
    95: ("Thunderstorm", "cloud"),
}


def _live_disabled() -> bool:
    return (os.getenv("DISABLE_LIVE_APIS") or "").strip().lower() in ("1", "true", "yes")


def _cache_get(key: str) -> Any:
    entry = _CACHE.get(key)
    if entry and entry[0] > time.time():
        return entry[1]
    return None


def _cache_set(key: str, val: Any, ttl_seconds: int = 300) -> None:
    if len(_CACHE) > 128:
        _CACHE.clear()
    _CACHE[key] = (time.time() + ttl_seconds, val)


def _wind_direction_text(deg: Optional[float]) -> str:
    if deg is None:
        return "Gentle breeze"
    dirs = [
        "From north",
        "From northeast",
        "From east",
        "From southeast",
        "From south",
        "From southwest",
        "From west",
        "From northwest",
    ]
    return dirs[int(((deg + 22.5) % 360) // 45)]


async def geocode_location(location: str) -> tuple[float, float, str]:
    raw = (location or "Warangal, India").strip()
    key = raw.lower()
    if key in KNOWN_COORDS:
        return KNOWN_COORDS[key]

    cached = _cache_get(f"geo:{key}")
    if cached:
        return cached

    if not _live_disabled():
        query_name = raw.split(",")[0].strip()
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                r = await client.get(
                    "https://geocoding-api.open-meteo.com/v1/search",
                    params={"name": query_name, "count": 1, "language": "en", "format": "json"},
                )
                if r.status_code == 200:
                    results = r.json().get("results") or []
                    if results:
                        top = results[0]
                        label = f"{top['name']}, {top.get('country', '')}".strip(", ")
                        coords = (float(top["latitude"]), float(top["longitude"]), label)
                        _cache_set(f"geo:{key}", coords, ttl_seconds=3600)
                        return coords
        except Exception:
            pass

    return KNOWN_COORDS["warangal, india"]


async def fetch_live_weather(location: str) -> Optional[dict]:
    if _live_disabled():
        return None

    lat, lon, resolved_name = await geocode_location(location)
    cache_key = f"wx:{lat:.3f}:{lon:.3f}"
    cached = _cache_get(cache_key)
    if cached:
        return cached

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m,wind_direction_10m",
        "hourly": "temperature_2m,precipitation_probability,weather_code,soil_temperature_0cm,soil_moisture_0_to_1cm,soil_moisture_3_to_9cm,et0_fao_evapotranspiration",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum,uv_index_max,sunrise,sunset",
        "timezone": "auto",
        "forecast_days": 7,
    }
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.get("https://api.open-meteo.com/v1/forecast", params=params)
            if r.status_code != 200:
                return None
            data = r.json()
    except Exception:
        return None

    cur = data.get("current") or {}
    hourly = data.get("hourly") or {}
    daily = data.get("daily") or {}

    temp_c = round(cur.get("temperature_2m", 28))
    feels_like_c = round(cur.get("apparent_temperature", temp_c))
    humidity_pct = round(cur.get("relative_humidity_2m", 60))
    wind_kmh = round(cur.get("wind_speed_10m", 10))
    wind_dir = _wind_direction_text(cur.get("wind_direction_10m"))
    wmo_code = int(cur.get("weather_code", 0) or 0)
    condition, _ = _WMO_LABELS.get(wmo_code, ("Clear skies", "spark"))

    d_max = daily.get("temperature_2m_max") or [temp_c + 4]
    d_min = daily.get("temperature_2m_min") or [temp_c - 4]
    d_rain_p = daily.get("precipitation_probability_max") or [15]
    d_rain_mm = daily.get("precipitation_sum") or [0.0]
    d_uv = daily.get("uv_index_max") or [6.0]
    d_codes = daily.get("weather_code") or [wmo_code]
    d_times = daily.get("time") or []
    sunrises = daily.get("sunrise") or []
    sunsets = daily.get("sunset") or []

    def _fmt_hhmm(iso_str: str, fallback: str) -> str:
        if "T" in iso_str:
            try:
                dt = datetime.fromisoformat(iso_str)
                return dt.strftime("%I:%M %p").lstrip("0")
            except ValueError:
                pass
        return fallback

    sunrise = _fmt_hhmm(sunrises[0], "6:15 AM") if sunrises else "6:15 AM"
    sunset = _fmt_hhmm(sunsets[0], "5:50 PM") if sunsets else "5:50 PM"

    # Match hourly slice starting near current timestamp
    h_times = hourly.get("time") or []
    h_temps = hourly.get("temperature_2m") or []
    h_rain = hourly.get("precipitation_probability") or []
    h_codes = hourly.get("weather_code") or []
    h_soil_m0 = hourly.get("soil_moisture_0_to_1cm") or []
    h_soil_m1 = hourly.get("soil_moisture_3_to_9cm") or []
    h_soil_t = hourly.get("soil_temperature_0cm") or []
    h_et0 = hourly.get("et0_fao_evapotranspiration") or []

    cur_time_str = (cur.get("time") or "")[:13]
    start_idx = 0
    for idx, t in enumerate(h_times):
        if t.startswith(cur_time_str):
            start_idx = idx
            break

    hourly_slots = []
    for offset in range(8):
        i = min(start_idx + offset, len(h_times) - 1) if h_times else -1
        if i < 0:
            break
        label = "Now" if offset == 0 else _fmt_hhmm(h_times[i], f"+{offset}h").replace(":00 ", " ")
        code_i = int(h_codes[i]) if i < len(h_codes) and h_codes[i] is not None else 0
        _, icon_i = _WMO_LABELS.get(code_i, ("Clear", "spark"))
        hourly_slots.append({
            "time": label,
            "temp": f"{round(h_temps[i])}°" if i < len(h_temps) and h_temps[i] is not None else f"{temp_c}°",
            "rain": f"{int(h_rain[i] or 0)}%" if i < len(h_rain) else "0%",
            "icon": icon_i,
        })

    forecast_7d = []
    for i in range(min(7, len(d_times))):
        try:
            day_name = datetime.fromisoformat(d_times[i]).strftime("%a")
        except ValueError:
            day_name = f"Day {i + 1}"
        cond_i, _ = _WMO_LABELS.get(int(d_codes[i] or 0) if i < len(d_codes) else 0, ("Clear", "spark"))
        forecast_7d.append({
            "day": day_name,
            "date": d_times[i],
            "condition": cond_i,
            "high": round(d_max[i]) if i < len(d_max) else temp_c,
            "low": round(d_min[i]) if i < len(d_min) else temp_c - 6,
            "rain": f"{int(d_rain_p[i] or 0)}%" if i < len(d_rain_p) else "0%",
            "rain_mm": round(float(d_rain_mm[i] or 0.0), 1) if i < len(d_rain_mm) else 0.0,
        })

    rain_chance = int(d_rain_p[0] or 0)
    rain_sum = round(float(d_rain_mm[0] or 0.0), 1)
    uv_val = round(float(d_uv[0] or 5.0))
    uv_label = f"{uv_val} {'Very High' if uv_val >= 8 else 'High' if uv_val >= 6 else 'Moderate' if uv_val >= 3 else 'Low'}"

    # Live soil moisture & ET0 from Open-Meteo
    sm0 = h_soil_m0[start_idx] if start_idx < len(h_soil_m0) and h_soil_m0[start_idx] is not None else 0.24
    sm1 = h_soil_m1[start_idx] if start_idx < len(h_soil_m1) and h_soil_m1[start_idx] is not None else sm0
    soil_moisture_pct = round(min(95, max(12, ((float(sm0) + float(sm1)) / 2.0) * 165)))
    soil_temp_c = round(float(h_soil_t[start_idx]), 1) if start_idx < len(h_soil_t) and h_soil_t[start_idx] is not None else float(temp_c)
    et0_daily = round(sum(float(x or 0) for x in h_et0[:24]), 1) if h_et0 else 3.8

    # Farming condition score (0-100) & smart advisory
    score = 94
    if wind_kmh > 24:
        score -= 18
    elif wind_kmh > 15:
        score -= 8
    if rain_chance >= 70:
        score -= 16
    elif rain_chance >= 40:
        score -= 7
    if temp_c >= 38 or temp_c <= 8:
        score -= 14
    score = max(40, min(98, score))

    rating = "Excellent conditions" if score >= 82 else "Good conditions" if score >= 68 else "Caution advised"
    if rain_chance >= 60:
        adv_title = "Delay spraying & fertilizer before rain"
        adv_body = f"{rain_chance}% rain chance ({rain_sum} mm expected). Hold foliar sprays and schedule drainage checks."
    elif wind_kmh >= 18:
        adv_title = "Avoid daytime pesticide spraying"
        adv_body = f"Wind speed at {wind_kmh} km/h increases spray drift. Wait until calm evening hours."
    else:
        adv_title = "Plan irrigation for early evening"
        adv_body = f"Low wind ({wind_kmh} km/h) and ET0 {et0_daily} mm/day favor 5:30–7:00 PM irrigation to reduce evaporation."

    now_dt = datetime.now(timezone.utc)
    result = {
        "location": resolved_name,
        "coordinates": {"lat": lat, "lon": lon},
        "source": "Open-Meteo Live",
        "updated_at": now_dt.strftime("%Y-%m-%d %H:%M UTC"),
        "date_label": datetime.now().strftime("%A, %d %B"),
        "temp_c": temp_c,
        "feels_like_c": feels_like_c,
        "high_c": round(d_max[0]),
        "low_c": round(d_min[0]),
        "condition": condition,
        "humidity_pct": humidity_pct,
        "wind_kmh": wind_kmh,
        "wind_dir": wind_dir,
        "rain_chance_pct": rain_chance,
        "rain_mm": f"{rain_sum} mm expected",
        "uv_index": uv_label,
        "uv_note": "Protection advised" if uv_val >= 6 else "Normal outdoor exposure",
        "sunrise": sunrise,
        "sunset": sunset,
        "farming_score": score,
        "condition_rating": rating,
        "advisory_title": adv_title,
        "advisory_body": adv_body,
        "soil_moisture_pct": soil_moisture_pct,
        "soil_temp_c": soil_temp_c,
        "et0_mm": et0_daily,
        "hourly": hourly_slots,
        "forecast_7d": forecast_7d,
    }
    _cache_set(cache_key, result, ttl_seconds=300)
    return result


async def fetch_nasa_agro_summary(lat: float, lon: float) -> Optional[dict]:
    if _live_disabled():
        return None

    cache_key = f"nasa:{lat:.2f}:{lon:.2f}"
    cached = _cache_get(cache_key)
    if cached:
        return cached

    end_dt = datetime.now(timezone.utc) - timedelta(days=2)
    start_dt = end_dt - timedelta(days=6)
    params = {
        "parameters": "T2M,RH2M,PRECTOTCORR,ALLSKY_SFC_SW_DWN",
        "community": "AG",
        "longitude": round(lon, 4),
        "latitude": round(lat, 4),
        "start": start_dt.strftime("%Y%m%d"),
        "end": end_dt.strftime("%Y%m%d"),
        "format": "JSON",
    }
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.get("https://power.larc.nasa.gov/api/temporal/daily/point", params=params)
            if r.status_code != 200:
                return None
            param = (r.json().get("properties") or {}).get("parameter") or {}
    except Exception:
        return None

    def _valid_vals(d: dict) -> list[float]:
        return [float(v) for v in d.values() if v is not None and float(v) > -900]

    temps = _valid_vals(param.get("T2M") or {})
    rhs = _valid_vals(param.get("RH2M") or {})
    rains = _valid_vals(param.get("PRECTOTCORR") or {})
    solars = _valid_vals(param.get("ALLSKY_SFC_SW_DWN") or {})

    avg_t = round(sum(temps) / len(temps), 1) if temps else 25.0
    avg_rh = round(sum(rhs) / len(rhs), 1) if rhs else 62.0
    rain_7d = round(sum(rains), 1) if rains else 4.0
    avg_solar = round(sum(solars) / len(solars), 1) if solars else 17.5

    # Simple agro-yield adjustment factor from solar energy & temperature comfort
    factor = 1.0
    if 15.0 <= avg_solar <= 24.0 and 18.0 <= avg_t <= 32.0:
        factor = 1.05
    elif avg_t > 36.0 or rain_7d > 90.0:
        factor = 0.94

    summary = {
        "source": "NASA POWER Agroclimatology",
        "avg_temp_c": avg_t,
        "avg_humidity_pct": avg_rh,
        "rain_7d_mm": rain_7d,
        "avg_solar_mj_m2": avg_solar,
        "yield_factor": factor,
    }
    _cache_set(cache_key, summary, ttl_seconds=1800)
    return summary


async def fetch_live_soil_telemetry(location: str) -> Optional[dict]:
    if _live_disabled():
        return None

    wx = await fetch_live_weather(location)
    if not wx:
        return None

    lat = wx["coordinates"]["lat"]
    lon = wx["coordinates"]["lon"]
    cache_key = f"soil:{lat:.2f}:{lon:.2f}"
    cached = _cache_get(cache_key)
    if cached:
        return cached

    soilgrids_ph = None
    soilgrids_n = None
    soilgrids_soc = None
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.get(
                "https://rest.isric.org/soilgrids/v2.0/properties/query",
                params={
                    "lon": round(lon, 4),
                    "lat": round(lat, 4),
                    "property": ["phh2o", "nitrogen", "soc"],
                    "depth": "0-5cm",
                    "value": "mean",
                },
            )
            if r.status_code == 200:
                layers = (r.json().get("properties") or {}).get("layers") or []
                for layer in layers:
                    mean_val = ((layer.get("depths") or [{}])[0].get("values") or {}).get("mean")
                    if mean_val is None:
                        continue
                    if layer.get("name") == "phh2o":
                        soilgrids_ph = round(float(mean_val) / 10.0, 1)
                    elif layer.get("name") == "nitrogen":
                        soilgrids_n = round(float(mean_val) / 10.0, 1)
                    elif layer.get("name") == "soc":
                        soilgrids_soc = round(float(mean_val) / 10.0, 1)
    except Exception:
        pass

    telemetry = {
        "source": "Open-Meteo Soil + ISRIC SoilGrids" if soilgrids_ph else "Open-Meteo Soil Telemetry",
        "location": wx["location"],
        "soil_moisture_pct": wx["soil_moisture_pct"],
        "soil_temp_c": wx["soil_temp_c"],
        "et0_mm": wx["et0_mm"],
        "soilgrids_ph": soilgrids_ph,
        "soilgrids_nitrogen_g_kg": soilgrids_n,
        "soilgrids_organic_carbon_g_kg": soilgrids_soc,
        "updated_at": wx["updated_at"],
    }
    _cache_set(cache_key, telemetry, ttl_seconds=900)
    return telemetry


async def fetch_live_fx_rates() -> Optional[dict]:
    if _live_disabled():
        return None

    cached = _cache_get("fx:INR")
    if cached:
        return cached

    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as client:
            r = await client.get("https://open.er-api.com/v6/latest/INR")
            if r.status_code == 200:
                data = r.json()
                rates = data.get("rates") or {}
                if "USD" in rates:
                    payload = {
                        "source": "ExchangeRate-API Live",
                        "updated_at": data.get("time_last_update_utc", ""),
                        "rates": {
                            "INR": 1.0,
                            "USD": float(rates.get("USD", 0.012)),
                            "KES": float(rates.get("KES", 1.55)),
                            "BRL": float(rates.get("BRL", 0.068)),
                        },
                    }
                    _cache_set("fx:INR", payload, ttl_seconds=1800)
                    return payload
    except Exception:
        pass

    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as client:
            r = await client.get("https://api.frankfurter.dev/v1/latest?base=INR&symbols=USD,BRL")
            if r.status_code == 200:
                data = r.json()
                rates = data.get("rates") or {}
                payload = {
                    "source": "Frankfurter ECB Live",
                    "updated_at": data.get("date", ""),
                    "rates": {
                        "INR": 1.0,
                        "USD": float(rates.get("USD", 0.012)),
                        "KES": 1.55,
                        "BRL": float(rates.get("BRL", 0.068)),
                    },
                }
                _cache_set("fx:INR", payload, ttl_seconds=1800)
                return payload
    except Exception:
        pass

    return None


async def fetch_agmarknet_prices(
    state: str = "",
    district: str = "",
    commodity: str = "",
    limit: int = 100,
) -> Optional[list[dict]]:
    api_key = (os.getenv("DATA_GOV_IN_API_KEY") or "").strip()
    if not api_key or _live_disabled():
        return None

    from india_markets import infer_crop_category, lookup_msp

    st_key = (state or "all").strip()
    dist_key = (district or "all").strip()
    comm_key = (commodity or "all").strip()
    cache_key = f"agmarknet:{st_key.lower()}:{dist_key.lower()}:{comm_key.lower()}:{limit}"
    cached = _cache_get(cache_key)
    if cached:
        return cached

    params: dict[str, Any] = {
        "api-key": api_key,
        "format": "json",
        "limit": max(1, min(limit, 500)),
    }
    if state and state.lower() != "all india":
        params["filters[state]"] = state
    if district and district.lower() != "all":
        params["filters[district]"] = district
    if commodity and commodity.lower() != "all":
        params["filters[commodity]"] = commodity

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get(
                "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
                params=params,
            )
            if r.status_code == 200:
                records = r.json().get("records") or []
                parsed = []
                for idx, rec in enumerate(records, start=2000):
                    modal = float(rec.get("modal_price") or 0)
                    if modal <= 0:
                        continue
                    min_p = float(rec.get("min_price") or round(modal * 0.92))
                    max_p = float(rec.get("max_price") or round(modal * 1.08))
                    cname = (rec.get("commodity") or "Crop").strip()
                    mname = (rec.get("market") or "APMC").strip()
                    st_name = (rec.get("state") or state or "India").strip()
                    d_name = (rec.get("district") or district or "").strip()
                    # Estimate slight trend for sparkline since daily API returns a single snapshot
                    spread = round(((modal - min_p) / max(modal, 1)) * 100, 1)
                    parsed.append({
                        "id": idx,
                        "crop_name": cname,
                        "category": infer_crop_category(cname),
                        "variety": (rec.get("variety") or "FAQ").strip(),
                        "grade": (rec.get("grade") or "FAQ").strip(),
                        "state": st_name,
                        "district": d_name,
                        "market_name": mname if "market" in mname.lower() or "apmc" in mname.lower() or "mandi" in mname.lower() else f"{mname} APMC",
                        "distance_km": None,
                        "min_price": round(min_p),
                        "max_price": round(max_p),
                        "price_per_quintal": round(modal),
                        "msp": lookup_msp(cname),
                        "change_pct": round(min(4.5, max(-3.5, (modal - (min_p + max_p) / 2.0) / max(modal, 1) * 100 + spread * 0.1)), 1),
                        "trend_series": [
                            round(modal * 0.97),
                            round(modal * 0.98),
                            round(min_p + (modal - min_p) * 0.6),
                            round(modal * 0.99),
                            round(modal),
                        ],
                        "arrival_date": (rec.get("arrival_date") or datetime.now().strftime("%d/%m/%Y")).strip(),
                        "unit": "quintal",
                    })
                if parsed:
                    _cache_set(cache_key, parsed, ttl_seconds=900)
                    return parsed
    except Exception:
        pass

    return None
