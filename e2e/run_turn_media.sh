#!/bin/sh
# Run from the repository root with Docker BuildKit and Python 3.12 on Linux.
set -eu
work=$(mktemp -d)
tag="orysa-turn-check:$(basename "$work" | tr '[:upper:]' '[:lower:]')"
network=""
cleanup() {
    if [ -n "$network" ]; then docker network rm "$network" >/dev/null || true; fi
    docker image rm "$tag" >/dev/null 2>&1 || true
    rm -rf "$work"
}
trap cleanup EXIT
python3.12 -m pip download --only-binary=:all: -d "$work" playwright==1.55.0 websockets==16.0
# Only retry a failed base pull. A failing build or media check must still fail CI.
base=python:3.12-slim-bookworm
if ! docker pull "$base"; then
    echo "Docker Hub unavailable. Trying the Docker Official Image on Amazon ECR Public."
    base="public.ecr.aws/docker/library/$base"
    docker pull "$base"
fi
docker build --build-arg PYTHON_IMAGE="$base" --build-context wheels="$work" \
    -f e2e/turn.Dockerfile -t "$tag" .
network=$(docker network create --internal "orysa-turn-$(basename "$work")")
for protocol in tcp udp; do
    echo "Checking TURN over $protocol"
    docker run --rm --network "$network" --shm-size=512m "$tag" python e2e/turn_media.py --transport "$protocol"
done
echo "Checking sustained packet loss, latency and recovery over UDP"
docker run --rm --network "$network" --shm-size=512m "$tag" python e2e/turn_media.py --transport udp --mobile

for protocol in tcp udp; do
    echo "Checking isolated coturn 4.19.2 over $protocol"
    docker run --rm --network "$network" --shm-size=512m "$tag" python e2e/turn_media.py --candidate --transport "$protocol"
done
