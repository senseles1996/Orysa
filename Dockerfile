# Use the official Python image directly to avoid the public mirror quota.
FROM docker.io/library/python:3.12-slim
LABEL org.opencontainers.image.source=https://github.com/senseles1996/Orysa

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN python3 -m pip install --no-cache-dir websockets==16.0 boto3==1.45.7
COPY *.py README.md ./
COPY static ./static
COPY scripts ./scripts
COPY assets-b64 ./assets-b64
RUN python3 scripts/decode_assets.py && rm -rf assets-b64
RUN useradd --system --no-create-home orysa
ENV PORT=8000 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["sh", "scripts/lab_entry.sh"]
