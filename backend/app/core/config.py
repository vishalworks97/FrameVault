import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]  # FrameVault/backend
PROJECT_ROOT = BASE_DIR.parent                  # FrameVault
ASSETS_DIR = PROJECT_ROOT / "assets"
FRONTEND_DIST_DIR = PROJECT_ROOT / "frontend" / "dist"

IS_VERCEL = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))

# Supports Cloud MySQL (TiDB / Aiven / Railway / PlanetScale / RDS) or local MySQL
MYSQL_URL = (
    os.getenv("MYSQL_URL")
    or os.getenv("MYSQL_PUBLIC_URL")
    or ""
).strip()
DATABASE_URL = (MYSQL_URL or os.getenv("DATABASE_URL") or "").strip()

MYSQL_HOST = os.getenv("MYSQL_HOST", "").strip()
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306") or "3306")
MYSQL_USER = os.getenv("MYSQL_USER", "").strip()
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = (os.getenv("MYSQL_DATABASE") or os.getenv("MYSQLDATABASE") or "framevault").strip()
MYSQL_SSL_MODE = (os.getenv("MYSQL_SSL_MODE") or os.getenv("MYSQL_SSL") or "").strip()

DEFAULT_DB_PATH = Path(
    os.getenv(
        "FRAMEVAULT_DB_PATH",
        "/tmp/framevault.db" if IS_VERCEL else str(BASE_DIR / "framevault.db"),
    )
)

JWT_SECRET = os.getenv("FRAMEVAULT_SECRET", "framevault-dev-secret-key-change-in-prod")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_HOURS = 72

ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if o.strip()
]
ALLOWED_ORIGIN_REGEX = os.getenv("ALLOWED_ORIGIN_REGEX", r"^https://.*\.vercel\.app$")
AUTH_RATE_LIMIT_MAX = int(os.getenv("AUTH_RATE_LIMIT_MAX", "20"))
AUTH_RATE_LIMIT_WINDOW_SEC = int(os.getenv("AUTH_RATE_LIMIT_WINDOW_SEC", "60"))
