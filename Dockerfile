# Docker Official Image mirrored on Amazon ECR Public.
FROM public.ecr.aws/docker/library/python:3.12-slim
LABEL org.opencontainers.image.source=https://github.com/senseles1996/Orysa

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
COPY *.py README.md ./
COPY static ./static
COPY docs/face-landmarker/sbom.cdx.json ./licenses/face-landmarker/
RUN ln static/face-LICENSE.txt licenses/face-landmarker/LICENSE && ln static/face-NOTICE.txt licenses/face-landmarker/NOTICE
COPY scripts ./scripts
COPY assets-b64 ./assets-b64
RUN python3 scripts/decode_assets.py && rm -rf assets-b64
COPY docker-entrypoint.sh ./

# База живе на окремому томі /data, щоб переживати оновлення контейнера.
# Entrypoint стартує root лише щоб віддати том користувачу orysa
# (Railway монтує volume root-власником), далі застосунок не root.
RUN mkdir -p /data/uploads && useradd --system --no-create-home orysa \
    && chown -R orysa /data /app && chmod +x docker-entrypoint.sh

# Прод-образ fail-closed: безпечні cookie/проксі й закрита бета за
# замовчуванням, щоб забутий env на Railway не відкрив реєстрацію.
ENV HOST=0.0.0.0 \
    PORT=8000 \
    DATABASE_PATH=/data/social.db \
    UPLOAD_DIR=/data/uploads \
    COOKIE_SECURE=1 \
    TRUST_PROXY=1 \
    WORKERS=1 \
    REGISTRATION_MODE=invite \
    USER_MEDIA_QUOTA_MB=250 \
    DISK_MIN_FREE_MB=128 \
    MAX_CONNECTIONS=16 \
    PYTHONUNBUFFERED=1

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python3 -c "import urllib.request,os; urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('PORT','8000')}/health\", timeout=4)"

CMD ["./docker-entrypoint.sh"]
