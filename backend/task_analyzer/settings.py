# backend/task_analyzer/settings.py

from pathlib import Path
import os

# BASE_DIR points to backend/ (the directory containing manage.py's parent)
BASE_DIR = Path(__file__).resolve().parent.parent

# FRONTEND_DIR points to the sibling 'frontend' directory at the repository root
FRONTEND_DIR = BASE_DIR.parent / "frontend"

# SECURITY
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "REPLACE_ME_WITH_SECRET")
DEBUG = os.environ.get("DJANGO_DEBUG", "True").lower() in ("1", "true", "yes")

# During development you can use localhost and 127.0.0.1
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")

# Application definition
INSTALLED_APPS = [
    # Default Django apps
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party (optional)
    "rest_framework",      # if you use DRF for API responses
    "corsheaders",         # optional: for CORS; keep if you installed django-cors-headers

    # Local apps
    "tasks",               # your app (task scoring, models, views)
]

MIDDLEWARE = [
    # If you use corsheaders, middleware must be high in the list
    "corsheaders.middleware.CorsMiddleware",

    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "task_analyzer.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Add FRONTEND_DIR so template loader can find index.html (if you're using template rendering)
        "DIRS": [str(FRONTEND_DIR)],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "task_analyzer.wsgi.application"

# Database: SQLite for quick local development
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": str(BASE_DIR / "db.sqlite3"),
    }
}

# Password validation (default)
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = "/static/"

# Serve frontend/ as additional static files source in development.
# STATICFILES_DIRS must contain the folder that holds your static assets (index.html, styles.css, script.js)
# We expect your files to live in repository_root/frontend/
STATICFILES_DIRS = [
    str(FRONTEND_DIR),
]

# When you run `collectstatic` for production, set STATIC_ROOT to where files will be collected.
STATIC_ROOT = str(BASE_DIR / "staticfiles")

# Default primary key
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---- Optional: CORS settings (only if you installed django-cors-headers) ----
# If you don't want CORS, remove 'corsheaders' from INSTALLED_APPS and remove CorsMiddleware above.
CORS_ALLOWED_ORIGINS = [
    "http://127.0.0.1:8000",
    "http://localhost:8000",
]
# Allow simple local dev origins quicker:
CORS_ALLOW_ALL_ORIGINS = os.environ.get("CORS_ALLOW_ALL_ORIGINS", "False").lower() in ("1", "true", "yes")

# ---- Logging (basic console logger for debugging) ----
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO" if not DEBUG else "DEBUG",
    },
}

# --- REST framework defaults (if using DRF) ---
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "DEFAULT_PARSER_CLASSES": (
        "rest_framework.parsers.JSONParser",
    ),
}
