import json
import logging
import os
import sys
import time
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

# 1. Configuration
PORT = int(os.getenv("PORT", "8080"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
ENVIRONMENT = os.getenv("ENVIRONMENT", "local")
VERSION = os.getenv("APP_VERSION", "0.1.0")


# 2. JSON logging
class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "time": self.formatTime(record),
            "level": record.levelname,
            "message": record.getMessage(),
            "environment": ENVIRONMENT,
        }
        entry.update(getattr(record, "fields", {}))
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
logging.basicConfig(level=LOG_LEVEL, handlers=[handler])
logger = logging.getLogger("app")

# 3. Metrics
REQUESTS = Counter("http_requests_total", "Total requests", ["method", "path", "status"])
ERRORS = Counter("http_errors_total", "Total 5xx errors", ["method", "path"])
LATENCY = Histogram("http_request_duration_seconds", "Request latency", ["method", "path"])


# 4. Startup and shutdown
@asynccontextmanager
async def lifespan(app):
    logger.info("application started")
    yield
    logger.info("application shutting down")


app = FastAPI(lifespan=lifespan)


# 5. Runs around every request
@app.middleware("http")
async def observe(request: Request, call_next):
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        duration = time.perf_counter() - start
        route = request.scope.get("route")
        path = route.path if route else "unmatched"
        REQUESTS.labels(request.method, path, str(status)).inc()
        LATENCY.labels(request.method, path).observe(duration)
        if status >= 500:
            ERRORS.labels(request.method, path).inc()
        logger.info("request", extra={"fields": {
            "method": request.method,
            "path": request.url.path,
            "status": status,
            "duration_ms": round(duration * 1000, 2),
        }})


# 6. Endpoints
@app.get("/")
def root():
    return {"message": "Hello from DevOps Task!", "status": "running", "version": VERSION}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    # Uvicorn handles SIGTERM: it stops accepting and finishes active requests
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_config=None,
                access_log=False, timeout_graceful_shutdown=10)