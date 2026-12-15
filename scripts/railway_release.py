"""Redeploy the Orysa image on Railway and verify the public client."""
import json
import os
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = os.getenv("ORYSA_BASE_URL", "https://orysa-production.up.railway.app").rstrip("/")
API = "https://backboard.railway.com/graphql/v2"

QUERY = """mutation Redeploy($service: String!, $env: String!) {
    serviceInstanceRedeploy(serviceId: $service, environmentId: $env)
}"""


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


def redeploy_once(service, environment, auth_header, auth_value):
    """One redeploy request. Returns the parsed GraphQL response.

    Raises HTTPError on an HTTP-level rejection so the caller can inspect
    the status and body instead of dying with a bare traceback.
    """
    payload = {"query": QUERY,
               "variables": {"service": service, "env": environment}}
    request = Request(API, data=json.dumps(payload).encode(),
                      headers={auth_header: auth_value,
                               "Content-Type": "application/json"})
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def redeploy(token, service, environment):
    """Ask Railway to redeploy, accepting either token kind.

    Account/workspace tokens authenticate with an Authorization Bearer
    header; project tokens use the Project-Access-Token header instead.
    A 401/403 on the first style retries once with the other style, and
    any remaining rejection is reported with its status and body so the
    Actions log shows exactly what Railway said.
    """
    attempts = (("Authorization", "Bearer " + token),
                ("Project-Access-Token", token))
    last_error = None
    for header, value in attempts:
        try:
            result = redeploy_once(service, environment, header, value)
        except HTTPError as error:
            body = error.read().decode("utf-8", "replace")[:500]
            last_error = "HTTP %s: %s" % (error.code, body)
            if error.code in (401, 403):
                continue
            raise SystemExit("Railway redeploy request failed: " + last_error)
        errors = result.get("errors")
        if errors:
            messages = "; ".join(
                str(item.get("message", item)) for item in errors)
            raise SystemExit("Railway rejected the redeploy request: "
                             + messages)
        if not result.get("data", {}).get("serviceInstanceRedeploy"):
            raise SystemExit("Railway rejected the redeploy request: "
                             "empty response")
        return
    raise SystemExit("Railway rejected the redeploy request "
                     "(tried account and project token auth): " + last_error)


def main():
    token = os.getenv("RAILWAY_API_TOKEN")
    service = os.getenv("RAILWAY_SERVICE_ID")
    environment = os.getenv("RAILWAY_ENVIRONMENT_ID")
    if not all((token, service, environment)):
        print("::warning::Docker published. Railway requires RAILWAY_API_TOKEN, "
              "RAILWAY_SERVICE_ID and RAILWAY_ENVIRONMENT_ID. Redeploy manually.")
        return
    redeploy(token, service, environment)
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
