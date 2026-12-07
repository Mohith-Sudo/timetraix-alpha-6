# Gunicorn configuration for Horilla-HR
# This file provides advanced configuration options for the WSGI server

import multiprocessing
import os

# Bind settings
bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
host = "0.0.0.0"
port = int(os.environ.get("PORT", "8000"))

# Worker settings
# `or`, not a get() default: docker-compose.prod.yml passes GUNICORN_WORKERS
# through as an empty string when .env leaves it unset, and int("") crashes.
workers = int(
    os.environ.get("GUNICORN_WORKERS")
    or max(2, min(multiprocessing.cpu_count() * 2 + 1, 8))
)
worker_class = "gthread"
# Keep threads low on Windows Docker + SQLite so one hung request
# cannot starve login / healthchecks (OOM / WORKER TIMEOUT).
threads = int(os.environ.get("GUNICORN_THREADS") or 2)
worker_connections = 1000
max_requests = 500
max_requests_jitter = 50
# preload_app is disabled with gthread workers to avoid ORM connection issues
preload_app = False

# Timeout settings
timeout = int(os.environ.get("GUNICORN_TIMEOUT") or 90)
keepalive = 5
graceful_timeout = 30

# Logging
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("GUNICORN_LOG_LEVEL", "info")
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Process naming
proc_name = "horilla-hrms"

# Server mechanics
pidfile = "/tmp/gunicorn.pid"
user = None  # Run as current user in container
group = None
tmp_upload_dir = None

# Development settings
reload = os.environ.get("GUNICORN_RELOAD", "false").lower() == "true"

# SSL settings (if needed)
# ssl_keyfile = os.environ.get('SSL_KEYFILE')
# ssl_certfile = os.environ.get('SSL_CERTFILE')
