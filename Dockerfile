# Stage 1: install dependencies
FROM python:3.13.18-alpine3.24 AS builder
WORKDIR /build
RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

# Stage 2: the final image
FROM python:3.13.18-alpine3.24
ARG APP_VERSION=0.1.0
LABEL org.opencontainers.image.title="devops-task" \
      org.opencontainers.image.description="Small web service with metrics" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.source="https://github.com/YOUR_USERNAME/devops-task"

ENV APP_VERSION=${APP_VERSION} \
    PORT=8080 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/venv/bin:$PATH"

RUN adduser -S -D -H -u 10001 appuser
WORKDIR /srv
COPY --from=builder /venv /venv
COPY app ./app
USER 10001
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -q -O /dev/null "http://127.0.0.1:${PORT}/health" || exit 1

CMD ["python", "-m", "app.main"]