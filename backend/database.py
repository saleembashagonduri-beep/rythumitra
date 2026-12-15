from pathlib import Path
import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

IS_VERCEL = bool(os.getenv("VERCEL"))
DEFAULT_DB_PATH = Path("/tmp/rythu_mitra.db") if IS_VERCEL else (BASE_DIR / "rythu_mitra.db")

_UNSUPPORTED_LIBPQ_PARAMS = {"pgbouncer", "connection_limit", "pool_timeout"}


def normalize_database_url(raw_url: str) -> str:
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    elif url.startswith("postgresql+asyncpg://"):
        url = "postgresql+psycopg://" + url[len("postgresql+asyncpg://"):]
    elif url.startswith("postgresql+psycopg2://"):
        url = "postgresql+psycopg://" + url[len("postgresql+psycopg2://"):]

    if url.startswith("postgresql+psycopg://"):
        parts = urlsplit(url)
        query_pairs = [
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if k.lower() not in _UNSUPPORTED_LIBPQ_PARAMS
        ]
        if "supabase.co" in parts.netloc or "supabase.com" in parts.netloc:
            if not any(k.lower() == "sslmode" for k, _ in query_pairs):
                query_pairs.append(("sslmode", "require"))
        url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query_pairs), parts.fragment))

    return url


_default_sqlite_url = f"sqlite+aiosqlite:///{DEFAULT_DB_PATH.as_posix()}"
_raw_db_url = (os.getenv("DATABASE_URL") or "").strip() or _default_sqlite_url
DATABASE_URL = normalize_database_url(_raw_db_url)

is_sqlite = DATABASE_URL.startswith("sqlite")
connect_args = {"check_same_thread": False} if is_sqlite else (
    {"prepare_threshold": None} if "psycopg" in DATABASE_URL else {}
)

engine_kwargs = {
    "echo": False,
    "future": True,
    "connect_args": connect_args,
}
if IS_VERCEL and not is_sqlite:
    engine_kwargs["poolclass"] = NullPool
elif not is_sqlite:
    engine_kwargs["pool_pre_ping"] = True

engine = create_async_engine(DATABASE_URL, **engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

Base = declarative_base()


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    import models  # noqa: F401
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
