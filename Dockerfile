FROM docker.io/library/node:24-bookworm AS opencut
WORKDIR /build
COPY opencut/package*.json ./
RUN npm ci --legacy-peer-deps --ignore-scripts --no-audit --no-fund
RUN curl --fail --silent --show-error --location --retry 3 https://codeload.github.com/OpenCut-app/opencut-classic/tar.gz/cf5e79e919144200294fb9fed22a222592a0aeea -o /tmp/classic.tar.gz \
    && echo "d08e7e11b21142be4bdf88b8dc8e61524f43304b5c8c21c3abbad1bc1fcd2533  /tmp/classic.tar.gz" | sha256sum -c - \
    && mkdir /upstream && tar xzf /tmp/classic.tar.gz -C /upstream --strip-components=1 \
    && cd /upstream/apps/web && cp -r src public tsconfig.json postcss.config.mjs /build/
COPY opencut/ ./
RUN node adapt.mjs && node_modules/.bin/vite build && cp /upstream/LICENSE dist/LICENSE.txt

# Use the official Python image directly to avoid the public mirror quota.
FROM docker.io/library/python:3.12-slim
LABEL org.opencontainers.image.source=https://github.com/senseles1996/Orysa

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN python3 -m pip install --no-cache-dir websockets==16.0 boto3==1.45.7 sentry-sdk==2.78.0
# Keep inference assets in the image, off the user media volume. No outbound
# model calls or startup downloads. A failed integrity check aborts the build.
COPY requirements-living.txt ./
COPY docs/licenses/Apache-2.0.txt /opt/orysa-minilm/LICENSE
RUN python3 -m pip install --no-cache-dir --only-binary=:all: -r requirements-living.txt
COPY living_minilm.py ./
COPY tools/install_living_minilm.py ./tools/
ENV ORYSA_MINILM_DIR=/opt/orysa-minilm
RUN python3 tools/install_living_minilm.py "$ORYSA_MINILM_DIR" && python3 -c "import living_minilm as m; assert m.preload() and m.classify('підемо на каву?') == 'coffee'"
COPY *.py README.md ./
COPY static ./static
COPY --from=opencut /build/dist ./opencut-dist
COPY scripts ./scripts
COPY assets-b64 ./assets-b64
RUN python3 scripts/decode_assets.py && rm -rf assets-b64
COPY docker-entrypoint.sh ./

# База живе на окремому томі /data, щоб переживати оновлення контейнера.
# Entrypoint стартує root лише щоб віддати том користувачу orysa
# (Railway монтує volume root-власником), далі застосунок не root.
RUN mkdir -p /data/uploads && useradd --system --no-create-home orysa \
    && chown -R orysa /data /app && chmod +x docker-entrypoint.sh

# MiniLM and static media share the same memory budget. A fixed 128 KiB
# glibc trim threshold releases temporary heap space after large reads.
ENV MALLOC_TRIM_THRESHOLD_=131072

# Entrypoint resolves auto for the existing Orysa site. Other sites require invites.
ENV HOST=0.0.0.0 \
    PORT=8000 \
    DATABASE_PATH=/data/social.db \
    UPLOAD_DIR=/data/uploads \
    COOKIE_SECURE=1 \
    TRUST_PROXY=1 \
    WORKERS=1 \
    REGISTRATION_MODE=auto \
    USER_MEDIA_QUOTA_MB=250 \
    DISK_MIN_FREE_MB=128 \
    MAX_CONNECTIONS=16 \
    PYTHONUNBUFFERED=1

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python3 -c "import urllib.request,os; urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('PORT','8000')}/health\", timeout=4)"

CMD ["./docker-entrypoint.sh"]
