# Test-only image. Run on an internal Docker network with no published ports.
FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends chromium coturn fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
RUN --mount=type=bind,from=wheels,target=/wheels pip install --no-index --find-links=/wheels playwright==1.55.0
WORKDIR /opt/orysa
COPY . ./
RUN python scripts/decode_assets.py && chmod -R a+rX /opt/orysa && useradd --create-home studio
USER studio
CMD ["python", "e2e/turn_media.py"]
