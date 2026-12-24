import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", BASE_DIR.parent / "frontend" / "dist"))

# Off unless asked for, so that a forgotten variable cannot expose the debug pages.
# manage.py turns it on for development.
DEBUG = os.getenv("DJANGO_DEBUG", "0") == "1"
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-only-insecure-key" if DEBUG else "")
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
if render_host := os.getenv("RENDER_EXTERNAL_HOSTNAME"):  # Render sets it by itself
    ALLOWED_HOSTS.append(render_host)
# Only for a page that is served apart from the API, as on Render.
CORS_ALLOWED_ORIGINS = [o for o in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if o]

INSTALLED_APPS = [
    "corsheaders",
    "rest_framework",
    "routing",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "django.middleware.common.CommonMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv("SQLITE_PATH", BASE_DIR / "db.sqlite3"),
    }
}
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        # One entry per weather cell and day, so the default of 300 is too small.
        "OPTIONS": {"MAX_ENTRIES": 20_000},
    }
}

# OpenStreetMap blocks the map unless it is told which site asks for it, and
# Django's default ("same-origin") hides that from other sites.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Django can serve the built React app too, so one container is enough to run it all.
WHITENOISE_ROOT = FRONTEND_DIST if FRONTEND_DIST.exists() else None
WHITENOISE_INDEX_FILE = True
# Vite puts a hash of the content in these names, so browsers can keep them forever.
WHITENOISE_IMMUTABLE_FILE_TEST = r"^/assets/"

# To the console, where Docker and the hosting services collect it. Django's
# default setup says nothing about a 500 when DEBUG is off.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "line": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"},
    },
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "line"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "routing": {"level": os.getenv("LOG_LEVEL", "INFO")},
    },
}

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    "EXCEPTION_HANDLER": "routing.exceptions.exception_handler",
    # One plan can need hundreds of forecasts, and the weather quota is shared.
    "DEFAULT_THROTTLE_RATES": {"places": "60/min", "plan": "10/min", "heatmap": "20/min"},
    # How many proxies are in front. With 0, X-Forwarded-For is ignored, because
    # anyone could send a fake one to avoid the limit.
    "NUM_PROXIES": int(os.getenv("DJANGO_NUM_PROXIES", "0")),
}
