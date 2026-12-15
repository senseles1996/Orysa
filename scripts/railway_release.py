"""Redeploy the Orysa image on Railway and verify the public client."""
import json
import os
from pathlib import Path
import time
from urllib.request import Request, urlopen

BASE = os.getenv("ORYSA_BASE_URL", "https://orysa-production.up.railway.app").rstrip("/")
API = "https://backboard.railway.com/graphql/v2"


def current():
    for path in ("/health", "/ready"):
        with urlopen(BASE + path, timeout=10) as response:
            if response.status != 200 or json.load(response).get("ok") is not True:
                return False
    for name in ("revision.txt", "styles.css", "app.js", "studio-export.js", "group-calls.js", "photo3d.js", "avatar3d.js"):
        path = "static/" + name
        with urlopen(BASE + "/" + path + "?release=" + os.environ["GITHUB_SHA"],
                     timeout=10) as response:
            if response.read() != Path(path).read_bytes():
                return False
    return True


def main():
    token = os.getenv("RAILWAY_API_TOKEN")
    service = os.getenv("RAILWAY_SERVICE_ID")
    environment = os.getenv("RAILWAY_ENVIRONMENT_ID")
    if not all((token, service, environment)):
        print("::warning::Docker published. Railway requires RAILWAY_API_TOKEN, "
              "RAILWAY_SERVICE_ID and RAILWAY_ENVIRONMENT_ID. Redeploy manually.")
        return
    payload = {"query": """mutation Redeploy($service: String!, $env: String!) {
        serviceInstanceRedeploy(serviceId: $service, environmentId: $env)
    }""", "variables": {"service": service, "env": environment}}
    request = Request(API, data=json.dumps(payload).encode(),
                      headers={"Authorization": "Bearer " + token,
                               "Content-Type": "application/json"})
    with urlopen(request, timeout=20) as response:
        result = json.load(response)
    if result.get("errors") or not result.get("data", {}).get("serviceInstanceRedeploy"):
        raise SystemExit("Railway rejected the redeploy request")
    for _ in range(24):
        time.sleep(10)
        try:
            if current():
                print("Health, readiness and client files verified")
                return
        except (OSError, ValueError):
            continue
    raise SystemExit("Railway release could not be verified")


if __name__ == "__main__":
    main()
