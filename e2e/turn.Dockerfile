# Test-only image. Run on an internal Docker network with no published ports.
ARG PYTHON_IMAGE=python:3.12-slim-bookworm
# Compile only the isolated test binary, from the fixed upstream 4.19.2 commit.
FROM ${PYTHON_IMAGE} AS candidate
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential pkg-config libevent-dev libssl-dev libsqlite3-dev sqlite3 git ca-certificates
WORKDIR /build
RUN git init -q && git fetch --depth=1 https://github.com/coturn/coturn.git 32d62f3be6180bd9e870e5d5bb4c047075b4627c \
    && git checkout --detach FETCH_HEAD && ./configure && make -j2 \
    && bin/turnserver --version | grep -F '4.19.2'

FROM ${PYTHON_IMAGE}
COPY --from=candidate /build/bin/turnserver /opt/turnserver-4.19.2
RUN apt-get update && apt-get install -y --no-install-recommends chromium coturn fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
RUN --mount=type=bind,from=wheels,target=/wheels pip install --no-index --find-links=/wheels playwright==1.55.0 websockets==16.0
WORKDIR /opt/orysa
COPY . ./
RUN python scripts/decode_assets.py && chmod -R a+rX /opt/orysa && useradd --create-home studio
USER studio
CMD ["python", "e2e/turn_media.py"]
