import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
secret_key = os.environ.get("DJANGO_SECRET_KEY", "").strip()
if not secret_key and not DEBUG:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be configured when DJANGO_DEBUG=0.")
SECRET_KEY = secret_key or "dev-only-not-secret"

_allowed = os.environ.get("DJANGO_ALLOWED_HOSTS", "*" if DEBUG else "").strip()
ALLOWED_HOSTS = [host.strip() for host in _allowed.split(",") if host.strip()]
if not ALLOWED_HOSTS or (not DEBUG and "*" in ALLOWED_HOSTS):
    raise ImproperlyConfigured(
        "DJANGO_ALLOWED_HOSTS must contain explicit hosts when DJANGO_DEBUG=0."
    )

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "reviews",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# Docker Compose sets DATABASE_URL to Postgres. Local/tests fall back to SQLite.
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=int(os.environ.get("DB_CONN_MAX_AGE", "60")),
        ssl_require=os.environ.get("DATABASE_SSL_REQUIRE", "0") == "1",
    )
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = os.environ.get("DJANGO_TIME_ZONE", "UTC")
DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024
REST_FRAMEWORK = {"UNAUTHENTICATED_USER": None}

SECURE_SSL_REDIRECT = (
    os.environ.get("DJANGO_SECURE_SSL_REDIRECT", "").strip()
    or ("0" if DEBUG else "1")
) == "1"
SECURE_HSTS_SECONDS = int(
    os.environ.get("DJANGO_SECURE_HSTS_SECONDS", "").strip()
    or ("0" if DEBUG else "31536000")
)
SECURE_HSTS_INCLUDE_SUBDOMAINS = (
    os.environ.get("DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", "").strip()
    or ("0" if DEBUG else "1")
) == "1"
SECURE_HSTS_PRELOAD = (
    os.environ.get("DJANGO_SECURE_HSTS_PRELOAD", "").strip()
    or ("0" if DEBUG else "1")
) == "1"
SESSION_COOKIE_SECURE = (
    os.environ.get("DJANGO_SESSION_COOKIE_SECURE", "").strip()
    or ("0" if DEBUG else "1")
) == "1"
CSRF_COOKIE_SECURE = (
    os.environ.get("DJANGO_CSRF_COOKIE_SECURE", "").strip()
    or ("0" if DEBUG else "1")
) == "1"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
if os.environ.get("DJANGO_TRUST_PROXY_SSL", "0") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# LLM: use any provider/SDK and read its key from the environment.
# The app must still start when no key is set.
LLM_KEY_NAMES = ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GROQ_API_KEY"]
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "").strip().lower()
_LLM_KEY_BY_PROVIDER = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "groq": "GROQ_API_KEY",
}
if LLM_PROVIDER:
    _required_key = _LLM_KEY_BY_PROVIDER.get(LLM_PROVIDER)
    LLM_CONFIGURED = bool(_required_key and os.environ.get(_required_key))
else:
    LLM_CONFIGURED = any(bool(os.environ.get(k)) for k in LLM_KEY_NAMES)
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "").strip()
LLM_TIMEOUT_SECONDS = float(os.environ.get("LLM_TIMEOUT_SECONDS", "60"))
LLM_MAX_RETRIES = int(os.environ.get("LLM_MAX_RETRIES", "2"))

CLASSIFY_BATCH_SIZE = int(os.environ.get("CLASSIFY_BATCH_SIZE", "15"))
CLASSIFY_POLL_SECONDS = float(os.environ.get("CLASSIFY_POLL_SECONDS", "2"))
CLASSIFY_STALE_AFTER_SECONDS = int(os.environ.get("CLASSIFY_STALE_AFTER_SECONDS", "900"))
SEED_SAMPLE_DATA = os.environ.get("SEED_SAMPLE_DATA", "0") == "1"
SAMPLE_REVIEWS_CSV = os.environ.get("SAMPLE_REVIEWS_CSV", "")
