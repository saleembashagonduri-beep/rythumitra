import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

TEST_DB_FILE = BACKEND_DIR / "test_rythu_mitra.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DB_FILE.as_posix()}"
os.environ["DISABLE_LIVE_APIS"] = "1"

from main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    if TEST_DB_FILE.exists():
        TEST_DB_FILE.unlink()
    with TestClient(app) as c:
        yield c
    if TEST_DB_FILE.exists():
        try:
            TEST_DB_FILE.unlink()
        except OSError:
            pass


def _auth_headers(client: TestClient, email: str, password: str) -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_health_and_country_config(client: TestClient):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    cfg = client.get("/api/v1/config/country/IN")
    assert cfg.status_code == 200
    assert cfg.json()["currency_code"] == "INR"


def test_auth_and_rbac_enforcement(client: TestClient):
    # Unauthenticated private & admin endpoints must return 401
    for path in (
        "/api/v1/auth/me",
        "/api/v1/dashboard",
        "/api/v1/farms",
        "/api/v1/admin/overview",
        "/api/v1/admin/users",
        "/api/v1/admin/export",
    ):
        assert client.get(path).status_code == 401, path

    # Non-admin farmer must receive 403 on admin routes
    farmer_headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")
    for admin_path in ("/api/v1/admin/overview", "/api/v1/admin/users", "/api/v1/admin/export"):
        assert client.get(admin_path, headers=farmer_headers).status_code == 403, admin_path

    # Admin user succeeds on admin routes
    admin_headers = _auth_headers(client, "admin@rythumitra.ag", "admin1234")
    assert client.get("/api/v1/admin/overview", headers=admin_headers).status_code == 200


def test_register_login_and_onboarding(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Lakshmi Devi",
            "email": "lakshmi@example.com",
            "phone": "+91 90000 11111",
            "country": "India",
            "password": "password123",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Newly registered accounts must NOT inherit hardcoded demo/Arjun profile or farm KPI defaults
    reg_user = reg.json()["user"]
    assert reg_user["district"] == ""
    assert reg_user["state"] == ""
    assert reg_user["primary_farm_name"] == ""
    assert reg_user["experience_years"] == 0
    assert reg_user["community_points"] == 0
    assert reg_user["stats"]["farms_count"] == 0

    fresh_dash = client.get("/api/v1/dashboard", headers=headers)
    assert fresh_dash.status_code == 200
    assert fresh_dash.json()["kpis"]["total_area_ha"] == 0.0
    assert fresh_dash.json()["kpis"]["expected_harvest_t"] == 0.0
    assert fresh_dash.json()["kpis"]["crop_health_pct"] == 0

    onboard = client.put(
        "/api/v1/auth/onboarding",
        headers=headers,
        json={
            "country": "India",
            "state": "Telangana",
            "district": "Nalgonda",
            "farm_size_tier": "2–10 hectares",
            "farming_type": "Organic farming",
            "main_crops": ["Rice", "Pulses"],
            "preferred_language": "తెలుగు",
        },
    )
    assert onboard.status_code == 200
    assert onboard.json()["user"]["district"] == "Nalgonda"
    assert onboard.json()["user"]["onboarding_completed"] is True

    # Starter farm should have been created during onboarding
    farms = client.get("/api/v1/farms", headers=headers)
    assert farms.status_code == 200
    assert len(farms.json()["farms"]) == 1

    # Login check
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "lakshmi@example.com", "password": "password123"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["email"] == "lakshmi@example.com"


def test_seeded_dashboard_farms_and_crops(client: TestClient):
    headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")
    dash = client.get("/api/v1/dashboard", headers=headers)
    assert dash.status_code == 200
    body = dash.json()
    assert body["greeting_name"] == "Arjun"
    assert body["kpis"]["farms_count"] == 3

    created_farm = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "East Orchard", "location": "Khammam", "area_ha": 5.2, "farming_type": "Organic farming"},
    )
    assert created_farm.status_code == 201
    assert created_farm.json()["farm"]["name"] == "East Orchard"

    created_crop = client.post(
        "/api/v1/crops",
        headers=headers,
        json={"name": "Turmeric", "field_name": "East Orchard", "area_ha": 2.4},
    )
    assert created_crop.status_code == 201
    crop_id = created_crop.json()["crop"]["id"]

    detail = client.get(f"/api/v1/crops/{crop_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["crop"]["name"] == "Turmeric"


def test_disease_scan_crop_specific_and_upload(client: TestClient):
    headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")
    r_rice = client.post(
        "/api/v1/disease/analyze",
        headers=headers,
        data={"crop_type": "Rice"},
        files={"image": ("rice-leaf.jpg", b"fake-jpeg-bytes", "image/jpeg")},
    )
    assert r_rice.status_code == 201
    scan = r_rice.json()["scan"]
    assert "Rice" in scan["disease_name"]
    assert scan["image_filename"] == "rice-leaf.jpg"
    assert scan["image_url"].startswith("/uploads/")

    scans = client.get("/api/v1/disease/scans", headers=headers)
    assert scans.status_code == 200
    assert any(s["image_filename"] == "rice-leaf.jpg" for s in scans.json()["scans"])


def test_soil_weather_markets_and_assistant(client: TestClient):
    headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")
    soil = client.post(
        "/api/v1/soil/samples",
        headers=headers,
        json={
            "field_name": "South Block",
            "soil_type": "Black cotton soil",
            "ph_level": 6.6,
            "nitrogen_mg_kg": 68,
            "phosphorus_mg_kg": 52,
            "potassium_mg_kg": 50,
            "moisture_pct": 42,
        },
    )
    assert soil.status_code == 201
    assert soil.json()["sample"]["overall_score"] >= 90

    weather = client.get("/api/v1/weather", headers=headers)
    assert weather.status_code == 200
    assert weather.json()["weather"]["temp_c"] == 28

    markets = client.get("/api/v1/markets?currency=USD", headers=headers)
    assert markets.status_code == 200
    assert markets.json()["currency_symbol"] == "$"

    convs = client.get("/api/v1/assistant/conversations", headers=headers)
    assert convs.status_code == 200
    conv_id = convs.json()["conversations"][0]["id"]
    msg = client.post(
        f"/api/v1/assistant/conversations/{conv_id}/messages",
        headers=headers,
        json={"content": "When should I irrigate?"},
    )
    assert msg.status_code == 200
    assert "5:30" in msg.json()["conversation"]["messages"][-1]["content"]


def test_calendar_community_schemes_contact_and_admin(client: TestClient):
    farmer_headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")
    admin_headers = _auth_headers(client, "admin@rythumitra.ag", "admin1234")

    act = client.post(
        "/api/v1/calendar/activities",
        headers=farmer_headers,
        json={"title": "Neem spray", "category": "scan-event", "activity_date": "2026-06-20", "activity_time": "6:00 PM"},
    )
    assert act.status_code == 201

    post = client.post(
        "/api/v1/community/posts",
        headers=farmer_headers,
        json={"content": "Mulching helped hold moisture all week!", "group_name": "Telangana Rice Growers"},
    )
    assert post.status_code == 201
    post_id = post.json()["post"]["id"]
    liked = client.post(f"/api/v1/community/posts/{post_id}/like", headers=farmer_headers)
    assert liked.status_code == 200
    assert liked.json()["post"]["likes_count"] == 1

    contact = client.post(
        "/api/v1/contact",
        json={"first_name": "Ravi", "last_name": "Kumar", "email": "ravi@farm.in", "contact_type": "Farmer", "message": "Need soil kit info"},
    )
    assert contact.status_code == 201

    admin_users = client.get("/api/v1/admin/users", headers=admin_headers)
    assert admin_users.status_code == 200
    assert len(admin_users.json()["users"]) >= 5

    export = client.get("/api/v1/admin/export", headers=admin_headers)
    assert export.status_code == 200
    assert "Arjun Reddy" in export.text


def test_extended_endpoints_and_persistence(client: TestClient):
    farmer_headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")
    admin_headers = _auth_headers(client, "admin@rythumitra.ag", "admin1234")

    prof = client.put(
        "/api/v1/auth/profile",
        headers=farmer_headers,
        json={"district": "Hanamkonda", "preferred_language": "తెలుగు"},
    )
    assert prof.status_code == 200
    assert prof.json()["user"]["district"] == "Hanamkonda"

    soil_up = client.post(
        "/api/v1/soil/upload",
        headers=farmer_headers,
        data={"field_name": "North Field"},
        files={"report": ("lab-report.pdf", b"%PDF-1.4 demo", "application/pdf")},
    )
    assert soil_up.status_code == 201
    assert soil_up.json()["sample"]["report_filename"] == "lab-report.pdf"

    alert = client.post(
        "/api/v1/markets/alerts",
        headers=farmer_headers,
        json={"crop_name": "Basmati Rice", "target_price": 3500},
    )
    assert alert.status_code == 201

    schemes = client.get("/api/v1/schemes", headers=farmer_headers)
    assert schemes.status_code == 200
    sid = schemes.json()["schemes"][0]["id"]
    applied = client.post(f"/api/v1/schemes/{sid}/apply", headers=farmer_headers)
    assert applied.status_code == 201

    notifs = client.get("/api/v1/notifications", headers=farmer_headers)
    assert notifs.status_code == 200
    if notifs.json()["notifications"]:
        nid = notifs.json()["notifications"][0]["id"]
        assert client.patch(f"/api/v1/notifications/{nid}/read", headers=farmer_headers).status_code == 200

    new_u = client.post(
        "/api/v1/admin/users",
        headers=admin_headers,
        json={"full_name": "Priya Nair", "email": "priya@rythumitra.ag", "country": "India", "role": "Expert"},
    )
    assert new_u.status_code == 201

    new_c = client.post(
        "/api/v1/admin/content",
        headers=admin_headers,
        json={"title": "Drip Fertigation Guide", "content_type": "Article", "author": "Dr. Maya Rao"},
    )
    assert new_c.status_code == 201
    cid = new_c.json()["item"]["id"]
    assert client.patch(f"/api/v1/admin/content/{cid}", headers=admin_headers, json={"status": "Published"}).status_code == 200


def test_supabase_postgres_url_normalization():
    from database import normalize_database_url

    assert (
        normalize_database_url("postgres://user:pass@host:5432/postgres")
        == "postgresql+psycopg://user:pass@host:5432/postgres"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/postgres?sslmode=require")
        == "postgresql+psycopg://user:pass@host:5432/postgres?sslmode=require"
    )
    assert (
        normalize_database_url("postgresql://postgres.ref:pw@aws-0-ap-south-1.pooler.supabase.com:6543/postgres")
        == "postgresql+psycopg://postgres.ref:pw@aws-0-ap-south-1.pooler.supabase.com:6543/postgres?sslmode=require"
    )
    assert (
        normalize_database_url(
            "postgresql+asyncpg://postgres.ref:pw@aws-0-ap-south-1.pooler.supabase.com:6543/postgres?pgbouncer=true&connection_limit=1"
        )
        == "postgresql+psycopg://postgres.ref:pw@aws-0-ap-south-1.pooler.supabase.com:6543/postgres?sslmode=require"
    )
    assert (
        normalize_database_url("postgresql+psycopg2://user:pass@host:5432/db?pgbouncer=true&connect_timeout=5")
        == "postgresql+psycopg://user:pass@host:5432/db?connect_timeout=5"
    )


def test_vercel_api_entrypoint_path_restoration(client: TestClient):
    root_dir = Path(__file__).resolve().parents[2]
    if str(root_dir) not in sys.path:
        sys.path.insert(0, str(root_dir))

    from api.index import app as vercel_app

    with TestClient(vercel_app) as vc:
        headers = _auth_headers(vc, "arjun@rythumitra.ag", "farmer123")

        r1 = vc.get("/api/v1/health")
        assert r1.status_code == 200
        assert r1.json()["status"] == "ok"

        r2 = vc.get("/api/index?__rm_path=/api/v1/health")
        assert r2.status_code == 200
        assert r2.json()["status"] == "ok"

        r3 = vc.get("/api/index?country=India&currency=USD&__rm_path=/api/v1/markets", headers=headers)
        assert r3.status_code == 200
        assert r3.json()["currency_symbol"] == "$"

        r4 = vc.get("/api/index", headers={"x-matched-path": "/api/v1/weather", **headers})
        assert r4.status_code == 200
        assert r4.json()["weather"]["temp_c"] == 28

        r5 = vc.get("/api/index?q=&status_filter=&__rm_path=/api/v1/farms", headers=headers)
        assert r5.status_code == 200
        assert len(r5.json()["farms"]) >= 3

        up = vc.post(
            "/api/index?__rm_path=/api/v1/disease/analyze",
            headers=headers,
            data={"crop_type": "Rice"},
            files={"image": ("vercel-leaf.jpg", b"fake-jpeg-bytes", "image/jpeg")},
        )
        assert up.status_code == 201
        img_url = up.json()["scan"]["image_url"]
        assert img_url.startswith("/uploads/")
        fetched = vc.get(f"/api/index?__rm_path={img_url}")
        assert fetched.status_code == 200
        assert fetched.content == b"fake-jpeg-bytes"

        r6 = vc.get("/api/index.py", headers={"x-forwarded-uri": "/api/v1/config/country/IN?ignored=1"})
        assert r6.status_code == 200
        assert r6.json()["currency_code"] == "INR"

        r7 = vc.get("/", headers={"x-original-uri": "/api/v1/health"})
        assert r7.status_code == 200
        assert r7.json()["status"] == "ok"

        r404 = vc.get("/api/index?__rm_path=/api/v1/does-not-exist")
        assert r404.status_code == 404


def test_vercel_middleware_clears_root_path_and_serverless_nullpool():
    import asyncio
    from main import VercelRewritePathMiddleware, app

    captured = {}

    async def dummy_asgi(scope, receive, send):
        captured["path"] = scope["path"]
        captured["root_path"] = scope.get("root_path")
        captured["query_string"] = scope.get("query_string")
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    mw = VercelRewritePathMiddleware(dummy_asgi)
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(msg):
        messages.append(msg)

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/api/index",
        "root_path": "/api",
        "query_string": b"__rm_path=/api/v1/health&foo=bar",
        "headers": [],
    }
    asyncio.run(mw(scope, receive, send))
    assert captured["path"] == "/api/v1/health"
    assert captured["root_path"] == ""
    assert captured["query_string"] == b"foo=bar"
    assert app is not None


def test_models_utcnow_is_naive_utc_and_vercel_json_valid():
    import json
    import re
    from models import utcnow

    dt = utcnow()
    assert dt.tzinfo is None

    root_dir = Path(__file__).resolve().parents[2]
    cfg = json.loads((root_dir / "vercel.json").read_text(encoding="utf-8"))
    assert cfg["outputDirectory"] == "frontend/dist"
    assert cfg["functions"]["api/index.py"]["includeFiles"] == "backend/**"

    api_rule = cfg["rewrites"][0]["source"]
    spa_rule = cfg["rewrites"][2]["source"]
    assert api_rule == "/api/((?!index$|index/|index\\.py$|index\\.py/).*)"
    api_re = re.compile(f"^{api_rule}$")
    assert api_re.match("/api/v1/health") is not None
    assert api_re.match("/api/index") is None
    assert api_re.match("/api/index.py") is None
    assert api_re.match("/api/index/sub") is None

    spa_re = re.compile(f"^{spa_rule}$")
    assert spa_re.match("/") is not None
    assert spa_re.match("/dashboard") is not None
    assert spa_re.match("/api/v1/health") is None
    assert spa_re.match("/api") is None
    assert spa_re.match("/uploads/scan.jpg") is None
    assert spa_re.match("/assets/index.js") is None
    assert spa_re.match("/favicon.png") is None


def test_live_apis_weather_soil_fx_and_endpoints(client, monkeypatch):
    import asyncio
    import live_apis

    class DummyResponse:
        def __init__(self, status_code, payload):
            self.status_code = status_code
            self._payload = payload

        def json(self):
            return self._payload

    class DummyAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url, params=None):
            if "api.open-meteo.com/v1/forecast" in url:
                return DummyResponse(
                    200,
                    {
                        "current": {
                            "time": "2026-12-20T12:00",
                            "temperature_2m": 31.4,
                            "relative_humidity_2m": 54,
                            "apparent_temperature": 33.1,
                            "precipitation": 0.0,
                            "weather_code": 1,
                            "wind_speed_10m": 12.2,
                            "wind_direction_10m": 135,
                        },
                        "hourly": {
                            "time": ["2026-12-20T12:00", "2026-12-20T13:00"],
                            "temperature_2m": [31.4, 32.0],
                            "precipitation_probability": [10, 15],
                            "weather_code": [1, 2],
                            "soil_temperature_0cm": [29.2, 30.0],
                            "soil_moisture_0_to_1cm": [0.24, 0.23],
                            "soil_moisture_3_to_9cm": [0.28, 0.27],
                            "et0_fao_evapotranspiration": [0.42, 0.45],
                        },
                        "daily": {
                            "time": ["2026-12-20", "2026-12-21"],
                            "weather_code": [1, 61],
                            "temperature_2m_max": [33.0, 30.0],
                            "temperature_2m_min": [21.0, 20.0],
                            "precipitation_probability_max": [15, 70],
                            "precipitation_sum": [0.0, 8.4],
                            "uv_index_max": [7.2, 5.1],
                            "sunrise": ["2026-12-20T06:30"],
                            "sunset": ["2026-12-20T17:45"],
                        },
                    },
                )
            if "power.larc.nasa.gov" in url:
                return DummyResponse(
                    200,
                    {
                        "properties": {
                            "parameter": {
                                "ALLSKY_SFC_SW_DWN": {"20261215": 18.5, "20261216": 19.1},
                                "T2M": {"20261215": 26.2, "20261216": 26.8},
                                "RH2M": {"20261215": 60.0, "20261216": 58.0},
                                "PRECTOTCORR": {"20261215": 1.2, "20261216": 0.4},
                            }
                        }
                    },
                )
            if "rest.isric.org" in url:
                return DummyResponse(
                    200,
                    {
                        "properties": {
                            "layers": [
                                {"name": "phh2o", "depths": [{"values": {"mean": 68}}]},
                                {"name": "nitrogen", "depths": [{"values": {"mean": 190}}]},
                                {"name": "soc", "depths": [{"values": {"mean": 140}}]},
                            ]
                        }
                    },
                )
            if "open.er-api.com" in url:
                return DummyResponse(
                    200,
                    {
                        "result": "success",
                        "time_last_update_utc": "Sun, 20 Dec 2026 00:00:01 +0000",
                        "rates": {"INR": 1.0, "USD": 0.0118, "KES": 1.52, "BRL": 0.068},
                    },
                )
            return DummyResponse(404, {})

    monkeypatch.setattr(live_apis.httpx, "AsyncClient", DummyAsyncClient)
    prev_flag = os.environ.get("DISABLE_LIVE_APIS")
    monkeypatch.setenv("DISABLE_LIVE_APIS", "0")
    live_apis._CACHE.clear()
    try:
        wx = asyncio.run(live_apis.fetch_live_weather("Warangal, India"))
        assert wx is not None
        assert wx["temp_c"] == 31
        assert wx["source"] == "Open-Meteo Live"
        assert wx["soil_moisture_pct"] == 43
        assert wx["et0_mm"] == 0.9

        nasa = asyncio.run(live_apis.fetch_nasa_agro_summary(17.9689, 79.5941))
        assert nasa is not None
        assert nasa["source"] == "NASA POWER Agroclimatology"

        soil_tel = asyncio.run(live_apis.fetch_live_soil_telemetry("Warangal, India"))
        assert soil_tel is not None
        assert soil_tel["soilgrids_ph"] == 6.8

        fx = asyncio.run(live_apis.fetch_live_fx_rates())
        assert fx is not None
        assert fx["rates"]["USD"] == 0.0118

        headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")

        w_res = client.get("/api/v1/weather?location=Warangal,%20India", headers=headers)
        assert w_res.status_code == 200
        w_data = w_res.json()["weather"]
        assert w_data["temp_c"] == 31
        assert w_data["source"] == "Open-Meteo Live"
        assert w_data["agro"]["source"] == "NASA POWER Agroclimatology"

        s_res = client.get("/api/v1/soil/samples", headers=headers)
        assert s_res.status_code == 200
        assert s_res.json()["live_telemetry"]["soilgrids_ph"] == 6.8

        m_res = client.get("/api/v1/markets?country=India&currency=USD", headers=headers)
        assert m_res.status_code == 200
        assert m_res.json()["fx_source"] == "ExchangeRate-API Live"

        d_res = client.get("/api/v1/dashboard", headers=headers)
        assert d_res.status_code == 200
        assert d_res.json()["weather_banner"]["temp_c"] == 31

        c_res = client.get("/api/v1/crops", headers=headers)
        assert c_res.status_code == 200
        assert len(c_res.json()["crops"]) >= 1
        assert c_res.json()["live_agro"]["weather_source"] == "Open-Meteo Live"
    finally:
        live_apis._CACHE.clear()
        if prev_flag is None:
            os.environ.pop("DISABLE_LIVE_APIS", None)
        else:
            os.environ["DISABLE_LIVE_APIS"] = prev_flag


def test_gemini_ai_chat_vision_and_soil(client, monkeypatch):
    import json
    import gemini_ai

    calls = []

    class DummyResponse:
        def __init__(self, status_code, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    class DummyGeminiClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def post(self, url, params=None, json=None):
            calls.append((url, json))
            if "gemini-3.5-flash-lite" in url or "gemini-3.8-flash" in url or "gemini-flash-latest" in url:
                return DummyResponse(404, {"error": {"message": "not found"}})
            user_parts = (json.get("contents") or [{}])[-1].get("parts") or []
            if any("inline_data" in p for p in user_parts):
                diag = {
                    "disease_name": "Bacterial leaf streak",
                    "disease_category": "Bacterial disease",
                    "severity": "Moderate",
                    "confidence_pct": 96,
                    "status_summary": "Treat affected paddy rows promptly.",
                    "symptoms": "Narrow water-soaked streaks on upper leaves.",
                    "treatment": "Spray copper oxychloride + streptocycline per label.",
                    "prevention": "Avoid overhead irrigation and use certified seed.",
                }
                return DummyResponse(
                    200,
                    {"candidates": [{"content": {"parts": [{"text": __import__("json").dumps(diag)}]}}]},
                )
            text_blob = " ".join(str(p.get("text") or "") for p in user_parts)
            if "agronomic recommendation" in text_blob:
                reply = "Maintain moist furrow irrigation and split top-dress potash for East Field."
            else:
                reply = "ఈ సాయంత్రం 5:30 నుండి 7:00 గంటల మధ్య నీరు పెట్టండి; తేమ 16% వద్ద ఉంది."
            return DummyResponse(200, {"candidates": [{"content": {"parts": [{"text": reply}]}}]})

    monkeypatch.setattr(gemini_ai.httpx, "AsyncClient", DummyGeminiClient)
    monkeypatch.setenv("DISABLE_LIVE_APIS", "0")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-placeholder-key")

    headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")

    convs = client.get("/api/v1/assistant/conversations", headers=headers)
    assert convs.status_code == 200
    assert convs.json()["ai_provider"] == "Gemini AI"
    conv_id = convs.json()["conversations"][0]["id"]

    chat = client.post(
        f"/api/v1/assistant/conversations/{conv_id}/messages",
        headers=headers,
        json={"content": "Should I irrigate today?", "language": "తెలుగు"},
    )
    assert chat.status_code == 200
    assert chat.json()["ai_provider"] == "Gemini Agent (gemini-2.5-flash)"
    assert "5:30" in chat.json()["conversation"]["messages"][-1]["content"]

    scan = client.post(
        "/api/v1/disease/analyze",
        headers=headers,
        data={"crop_type": "Rice"},
        files={"image": ("paddy-streak.jpg", b"fake-jpeg-image", "image/jpeg")},
    )
    assert scan.status_code == 201
    assert scan.json()["ai_provider"] == "Gemini Vision (gemini-2.5-flash)"
    assert scan.json()["scan"]["disease_name"] == "Bacterial leaf streak"
    assert scan.json()["scan"]["confidence_pct"] == 96

    soil = client.post(
        "/api/v1/soil/samples",
        headers=headers,
        json={
            "field_name": "East Field",
            "soil_type": "Loamy soil",
            "ph_level": 6.7,
            "nitrogen_mg_kg": 60,
            "phosphorus_mg_kg": 48,
            "potassium_mg_kg": 44,
            "moisture_pct": 38,
        },
    )
    assert soil.status_code == 201
    assert "potash" in soil.json()["sample"]["insight"]
    assert len(calls) >= 3


def test_forgot_and_reset_password_flow(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Reset Tester",
            "email": "reset.tester@example.com",
            "phone": "+91 91234 56789",
            "country": "India",
            "password": "oldpassword123",
        },
    )
    assert reg.status_code == 201
    access_token = reg.json()["access_token"]

    # Missing or wrong phone must be rejected
    bad1 = client.post("/api/v1/auth/forgot-password", json={"email": "reset.tester@example.com", "phone": ""})
    assert bad1.status_code == 400
    bad2 = client.post("/api/v1/auth/forgot-password", json={"email": "reset.tester@example.com", "phone": "0000000000"})
    assert bad2.status_code == 400

    # Access token must not work as password reset token
    wrong_tok = client.post(
        "/api/v1/auth/reset-password",
        json={"reset_token": access_token, "new_password": "newpassword456"},
    )
    assert wrong_tok.status_code == 400

    # Valid email + phone (normalized spacing/country code) issues reset token
    ok_forgot = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "reset.tester@example.com", "phone": "9123456789"},
    )
    assert ok_forgot.status_code == 200
    reset_token = ok_forgot.json()["reset_token"]
    assert reset_token

    # Password reset succeeds
    short_pw = client.post("/api/v1/auth/reset-password", json={"reset_token": reset_token, "new_password": "short"})
    assert short_pw.status_code == 400

    ok_reset = client.post(
        "/api/v1/auth/reset-password",
        json={"reset_token": reset_token, "new_password": "newpassword456"},
    )
    assert ok_reset.status_code == 200

    # Old password fails, new password succeeds
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset.tester@example.com", "password": "oldpassword123"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset.tester@example.com", "password": "newpassword456"},
    )
    assert new_login.status_code == 200


def test_assistant_media_photo_and_delete(client: TestClient, monkeypatch):
    import gemini_ai

    class DummyResponse:
        status_code = 200

        def json(self):
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "- Apply neem oil spray in the evening.\n- Monitor leaves in 3 days."}
                            ]
                        }
                    }
                ]
            }

    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def post(self, url, params=None, json=None):
            if json and "contents" in json and json["contents"]:
                assert json["contents"][0]["role"] == "user", f"Gemini contents must start with user role, got {json['contents'][0]['role']}"
            return DummyResponse()

    monkeypatch.setattr(gemini_ai.httpx, "AsyncClient", DummyClient)
    monkeypatch.setenv("DISABLE_LIVE_APIS", "0")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-placeholder-key")

    headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")
    conv = client.post(
        "/api/v1/assistant/conversations",
        headers=headers,
        json={"title": "Pest check", "language": "English"},
    )
    assert conv.status_code == 201
    conv_id = conv.json()["conversation"]["id"]

    media = client.post(
        f"/api/v1/assistant/conversations/{conv_id}/messages/media",
        headers=headers,
        data={"content": "What pest is on this leaf?", "language": "English"},
        files={"image": ("cotton-pest.jpg", b"fake-jpeg-bytes", "image/jpeg")},
    )
    assert media.status_code == 200
    assert "Gemini" in media.json()["ai_provider"]
    assert "neem oil" in media.json()["conversation"]["messages"][-1]["content"]

    deleted = client.delete(f"/api/v1/assistant/conversations/{conv_id}", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True


def test_disease_detection_full_api(client: TestClient):
    headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")

    cat = client.get("/api/v1/disease/catalog")
    assert cat.status_code == 200
    assert len(cat.json()["crops"]) >= 5

    created = client.post(
        "/api/v1/disease/analyze",
        headers=headers,
        data={"crop_type": "Wheat", "language": "English", "notes": "Yellow stripes on leaves"},
        files={"image": ("wheat-stripe.jpg", b"fake-image-bytes", "image/jpeg")},
    )
    assert created.status_code == 201
    scan_id = created.json()["scan"]["id"]

    listed = client.get("/api/v1/disease/scans?crop_type=Wheat", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["stats"]["total_scans"] >= 1
    assert any(s["id"] == scan_id for s in listed.json()["scans"])

    single = client.get(f"/api/v1/disease/scans/{scan_id}", headers=headers)
    assert single.status_code == 200
    assert single.json()["scan"]["crop_type"] == "Wheat"

    removed = client.delete(f"/api/v1/disease/scans/{scan_id}", headers=headers)
    assert removed.status_code == 200
    assert removed.json()["deleted"] is True

    missing = client.get(f"/api/v1/disease/scans/{scan_id}", headers=headers)
    assert missing.status_code == 404


def test_india_location_market_prices(client: TestClient):
    headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")

    locs = client.get("/api/v1/markets/locations")
    assert locs.status_code == 200
    loc_data = locs.json()
    assert len(loc_data["states"]) >= 20
    assert "Andhra Pradesh" in loc_data["states"]
    assert "Guntur" in [d["district"] for d in loc_data["districts_by_state"]["Andhra Pradesh"]]
    assert "Spices" in loc_data["categories"]

    ap_spices = client.get(
        "/api/v1/markets?country=India&state=Andhra%20Pradesh&district=Guntur&category=Spices",
        headers=headers,
    )
    assert ap_spices.status_code == 200
    data = ap_spices.json()
    assert data["selected_state"] == "Andhra Pradesh"
    assert data["selected_district"] == "Guntur"
    assert len(data["prices"]) >= 5
    first = data["prices"][0]
    assert first["state"] == "Andhra Pradesh"
    assert first["district"] == "Guntur"
    assert first["category"] == "Spices"
    assert first["min_price"] <= first["price"] <= first["max_price"]
    assert first["arrival_date"]
    assert len(first["trend_series"]) >= 3

    all_india = client.get(
        "/api/v1/markets?country=India&state=All%20India&q=rice",
        headers=headers,
    )
    assert all_india.status_code == 200
    ai_prices = all_india.json()["prices"]
    assert any("Rice" in p["crop_name"] for p in ai_prices)
    assert all_india.json()["top_movers"]

    punjab_usd = client.get(
        "/api/v1/markets?country=India&state=Punjab&currency=USD",
        headers=headers,
    )
    assert punjab_usd.status_code == 200
    assert punjab_usd.json()["currency_symbol"] == "$"
    assert punjab_usd.json()["selected_state"] == "Punjab"
    assert any(p["msp_display"] for p in punjab_usd.json()["prices"])


def test_autonomous_ai_agent_orchestration(client: TestClient, monkeypatch):
    import ai_agent

    async def fake_weather(location: str):
        return {
            "location": location,
            "coordinates": {"lat": 14.4673, "lon": 78.8242},
            "temp_c": 31,
            "condition": "Partly cloudy",
            "humidity_pct": 58,
            "wind_kmh": 11,
            "rain_chance_pct": 25,
            "rain_mm": "0.5 mm expected",
            "soil_moisture_pct": 42,
            "et0_mm": 4.2,
            "advisory_title": "Plan irrigation for early evening",
            "advisory_body": "Favor 5:30–7:00 PM irrigation.",
            "updated_at": "2026-12-28 10:00 UTC",
        }

    async def fake_nasa(lat: float, lon: float):
        return {"yield_factor": 1.05, "avg_temp_c": 29.0, "avg_solar_mj_m2": 18.2}

    monkeypatch.setattr(ai_agent, "fetch_live_weather", fake_weather)
    monkeypatch.setattr(ai_agent, "fetch_nasa_agro_summary", fake_nasa)

    headers = _auth_headers(client, "arjun@rythumitra.ag", "farmer123")
    conv = client.post(
        "/api/v1/assistant/conversations",
        headers=headers,
        json={"title": "Agent test", "language": "తెలుగు"},
    )
    assert conv.status_code == 201
    conv_id = conv.json()["conversation"]["id"]
    assert "నమస్కారం" in conv.json()["conversation"]["messages"][0]["content"]

    # 1. Weather query in Telugu (with common typo "wheater")
    wx_res = client.post(
        f"/api/v1/assistant/conversations/{conv_id}/messages",
        headers=headers,
        json={"content": "tell the kadapa wheater report", "language": "తెలుగు"},
    )
    assert wx_res.status_code == 200
    wx_body = wx_res.json()
    assert "weather_analysis_tool" in wx_body["tools_used"]
    reply = wx_body["conversation"]["messages"][-1]["content"]
    assert "వాతావరణ నివేదిక" in reply
    assert "Kadapa" in reply
    assert "31°C" in reply
    assert "active crops are progressing well" not in reply

    # 2. Multi-tool crop recommendation query
    rec_res = client.post(
        f"/api/v1/assistant/conversations/{conv_id}/messages",
        headers=headers,
        json={"content": "I have 3 acres of land in Telangana. Which crop should I grow?", "language": "English"},
    )
    assert rec_res.status_code == 200
    rec_body = rec_res.json()
    assert "crop_recommendation_tool" in rec_body["tools_used"]
    assert "weather_analysis_tool" in rec_body["tools_used"]
    assert "crop_price_tool" in rec_body["tools_used"]
    assert "soil_analysis_tool" in rec_body["tools_used"]
    assert "Top Crop Options for 3.0 acres" in rec_body["conversation"]["messages"][-1]["content"]

    # 3. Profit calculator query
    prof_res = client.post(
        f"/api/v1/assistant/conversations/{conv_id}/messages",
        headers=headers,
        json={"content": "What is the profit for 2 acres of cotton in Guntur?", "language": "English"},
    )
    assert prof_res.status_code == 200
    prof_body = prof_res.json()
    assert "profit_calculator_tool" in prof_body["tools_used"]
    assert "crop_price_tool" in prof_body["tools_used"]
    assert "Profit Estimate" in prof_body["conversation"]["messages"][-1]["content"]
    assert "Cotton" in prof_body["conversation"]["messages"][-1]["content"]

    # 4. Exact user prompt: "give the steps for rice crop framing" (typo included!)
    steps_en = client.post(
        f"/api/v1/assistant/conversations/{conv_id}/messages",
        headers=headers,
        json={"content": "give the steps for rice crop framing", "language": "English"},
    )
    assert steps_en.status_code == 200
    s_body = steps_en.json()
    assert "cultivation_guide_tool" in s_body["tools_used"]
    s_reply = s_body["conversation"]["messages"][-1]["content"]
    assert "Step-by-Step Guide for Paddy (Rice) Farming" in s_reply
    assert "Seed & Variety Selection" in s_reply
    assert "Transplanting" in s_reply
    assert "Harvesting & Storage" in s_reply
    assert "Live Weather (" not in s_reply
    assert "Market Prices (" not in s_reply

    steps_te = client.post(
        f"/api/v1/assistant/conversations/{conv_id}/messages",
        headers=headers,
        json={"content": "give the steps for rice crop framing", "language": "తెలుగు"},
    )
    assert steps_te.status_code == 200
    assert "సాగు విధానం" in steps_te.json()["conversation"]["messages"][-1]["content"]


def test_multilingual_tts_endpoint(client: TestClient, monkeypatch):
    import routers.assistant_calendar_community as acc

    captured = []

    class DummyAudioResp:
        status_code = 200
        content = b"ID3-fake-mp3-bytes"

    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url, params=None):
            captured.append((url, params))
            return DummyAudioResp()

    monkeypatch.setattr(acc.httpx, "AsyncClient", DummyClient)

    for lang_in, expected_tl in [("te", "te"), ("తెలుగు", "te"), ("hi", "hi"), ("ta", "ta"), ("kn", "kn"), ("mr", "mr"), ("sw", "sw")]:
        r = client.get("/api/v1/assistant/tts", params={"lang": lang_in, "text": "నమస్కారం రైతు మిత్ర"})
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("audio/mpeg")
        assert r.content == b"ID3-fake-mp3-bytes"
        assert captured[-1][1]["tl"] == expected_tl

    bad = client.get("/api/v1/assistant/tts", params={"lang": "te", "text": "   "})
    assert bad.status_code == 400
