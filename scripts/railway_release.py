"""Redeploy the Orysa image on Railway and verify the public client."""
import base64
import json
import os
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

if __package__:
    from .monitor import storage_problem
    from .wardrobe_appendix import ACTORS, DIRECTORY, Appendix
else:
    from monitor import storage_problem
    from wardrobe_appendix import ACTORS, DIRECTORY, Appendix

BASE = os.getenv("ORYSA_BASE_URL", "https://orysa-production.up.railway.app").rstrip("/")
API = "https://backboard.railway.com/graphql/v2"

QUERY = """mutation Redeploy($service: String!, $env: String!) {
    serviceInstanceRedeploy(serviceId: $service, environmentId: $env)
}"""


class NoRedirect(HTTPRedirectHandler):
    """Keep deployment credentials on the configured Railway API origin."""

    def redirect_request(self, *args, **kwargs):
        return None


urlopen = build_opener(NoRedirect()).open


# Keep the hall, its shared controls and all game modules on the same release.
GAME_FILES = tuple(
    f"{module}.{suffix}"
    for module in (
        "chat-cards", "chat-fleet", "chat-adventures", "sports-core", "chat-arena",
        "chat-tower", "chat-pool", "chat-rally", "chat-penalty", "chat-live",
        "chat-puzzle", "chat-play", "chat-practice", "chat-sky", "chat-catapult",
        "chat-resolve", "chat-stickers", "chat-boards", "chat-moments",
    )
    for suffix in ("js", "css")
)


CLIENT_FILES = (
    "portrait-player.js", "portrait-motion.js", "portrait-gestures.js", "personal-studio.js", "personal-motion.js", "runway.js", "runway-moves.js", "portrait-15.webp", "portrait-16.webp", "portrait-17.webp",
    "portrait-AvatarSDK-LICENSE.txt", "portrait-Eva-LICENSE.txt", "portrait-Quest-LICENSE.txt",
    "models/marta.glb", "models/solomiia.glb", "models/denys.glb",
    # Studio motion assets
    "models/mp03.glb",
    "portrait-18.webp",
    "models/mp05.glb",
    "portrait-19.webp",
    "models/mp08.glb",
    "portrait-22.webp",
    "models/mp09.glb",
    "portrait-23.webp",
    "models/yaryna.glb",
    "portrait-24.webp",
    "models/maksym.glb",
    *(f"faces-{i}.webp" for i in (15, 16, 17, 18, 19, 22, 23, 24, 25, 26, 27)),
    *(f"closet-{i}.webp" for i in (15, 16, 17, 25)),
    "portrait-25.webp",
    "portrait-26.webp", "portrait-27.webp", "models/zlata.glb", "models/taras.glb",
    "portrait-emotions.js", "portrait-still.js", "portrait-card0-ao.jpg", "portrait-card1-ao.jpg", "models/marta-closet.glb", "models/denys-closet.glb",
    "models/marta-hair.glb", "models/denys-hair.glb",
    "models/solomiia-closet.glb", "models/maksym-closet.glb",
    "models/solomiia-hair.glb", "models/maksym-hair.glb",
    "revision.txt", "sw.js", "styles.css", "app.js", "studio-export.js", "calls.js", "group-calls.js",
    "passkeys.js", "photo3d.js", "avatar3d.js", "showroom.js",
    "world-profile.css", "world-profile.js", "world-closet.css", "duel-chat.js", "duel-chat.css", "chat-gallery.js", "chat-gallery.css", "chat-portraits.js", "chat-portraits.css", "chat-inbox.css", "chat-lock.css", "chat-lock.js", "pearl-match.js", "pearl-match.css",
    *GAME_FILES,
    "connections.css", "connections.js",
    "radio.css", "radio-player.js", "radio-library.js", "radio-navigation.js", "radio-room.js", "radio.js", "chat-together.css", "chat-together.js", "together-music.js", "together-video.js",
    "dressing.webp", "dressing-wide.webp", "penthouse.js", "companion.js", "pet-wardrobe.js", "miso-3d.js", "miso-gear.glb", "miso-collection.webp", "miso-journey.webp", "miso-moon.webp", "miso-lantern.webp", "miso-aurora.webp", "miso-amber.webp", "miso-silver.webp", "miso-chestnut.webp", "miso-opal.webp", "miso-lagoon.webp", "miso-ember.webp", "miso-nebula.webp", "miso-lantern.mp4", "miso-aurora.mp4", "miso-night.js", "pet-games.js", "pet-bay.js", "pet-express.js", "miso.webp", "models/miso-maine-coon.glb", "penthouse.webp", "penthouse-wide.webp",
    "riviera.webp", "riviera-wide.webp", "personal-viewer.js",
    "aura-room.js", "aura-room.webp", "aura-on.webp", "aura-off.webp",
    "models/orysa-aura.glb", "orysa-aura.usdz",
    "world-closet.js", "world-feed.css", "world-feed.js", "world-loft.webp",
    "welcome.css", "welcome.js", "portrait-scan.js", "mediapipe-face.js", "face-atlas.json", "model-studio.js", "model-studio.css",
    "runway-3d.js", "runway-presence.js",
    "entry.css", "arrival.css", "arrival.js", "arrival.webp", "arrival-wide.webp", "arrival.mp3", "orysa-ring.mp3",
    "clear-nav.css", "clear-nav.js", "clear-feed.css", "clear-feed.js",
    "call-fullscreen.css", "call-fullscreen.js", "call-controls.css", "video-notes.css", "video-notes.js",
    "clear-search.css", "clear-search.js", "clear-chat.css", "clear-chat.js",
    "clear-studio.css", "clear-studio.js", "clear-settings.css", "clear-settings.js",
    "clear-shop.css", "clear-shop.js", "orysa-ui.css", "orysa-ui.js", "fluid-boot.js", "fluid-motion.js", "sound-identity.js", "orysa-message.mp3", "orysa-send.mp3", "orysa-confirm.mp3", "sealed.css", "sealed.js",
    "feed-video.css", "feed-video.js", "feed-views.js", "story-studio.js", "story-viewer.css", "story-viewer.js",
    "live-directory.js", "live-gifts.css", "live-gifts.js", "live-guests.css", "live-guests.js", "live-room.js", "live-sfu.js",
    "local-video-worker.js", "local-video.js", "phone-video.js", "meet.css", "personal-closet.js", "regional.css",
)


def client_bytes(path):
    """Check the same bytes Docker builds, even in a checkout without decoded assets."""
    # The shared wardrobe keeps the original b64 closets unchanged. The
    # Docker decoder reconstructs the exact final GLBs from the validated
    # appendix; compare those bytes, not the old models or local leftovers.
    for actor in ACTORS:
        if path == f"static/models/{actor}-closet.glb" and DIRECTORY.exists():
            with Appendix(Path(".")) as pack:
                return pack.reconstruct(actor)
    source = Path("assets-b64") / (path + ".b64")
    if source.is_file():
        return base64.b64decode(source.read_bytes())
    chunks = sorted(source.parent.glob(source.name + ".part[0-9][0-9][0-9]"))
    if chunks:
        # Docker joins the parts before decoding. Never accept a missing
        # middle chunk or compare a stale local GLB from a previous build.
        for n, part in enumerate(chunks, 1):
            if part.name != f"{source.name}.part{n:03d}":
                raise ValueError("Missing release asset part: " + path)
        return base64.b64decode(b"".join(part.read_bytes() for part in chunks))
    return Path(path).read_bytes()


def current():
    sha = os.environ["GITHUB_SHA"]
    for path in ("/health", "/ready"):
        with urlopen(BASE + path, timeout=10) as response:
            data = json.load(response)
            if response.status != 200 or not isinstance(data, dict) or data.get("ok") is not True:
                return False
            if path == "/health" and data.get("commit") != sha[:7]:
                return False
            if path == "/ready":
                ready = data
    with urlopen(BASE + "/version", timeout=10) as response:
        version = json.load(response)
        if response.status != 200 or not isinstance(version, dict) or version.get("commit") != sha:
            return False
    for name in CLIENT_FILES:
        path = "static/" + name
        with urlopen(BASE + "/" + path + "?release=" + sha,
                     timeout=10) as response:
            if response.read() != client_bytes(path):
                return False
    # Only report storage for the verified revision, not on every polling attempt.
    problem = storage_problem(ready)
    if problem:
        print("::warning::" + problem)
    else:
        print(f"Upload volume free: {ready['disk_free_mb']} MB")
    return True


def redeploy_once(service, environment, auth_header, auth_value):
    """Send exactly one request with the selected Railway authentication header."""
    payload = {"query": QUERY,
               "variables": {"service": service, "env": environment}}
    request = Request(API, data=json.dumps(payload).encode(),
                      headers={auth_header: auth_value,
                               "User-Agent": "Orysa-Release/1.0",
                               "Content-Type": "application/json"})
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def redeploy(token, service, environment):
    """Retry only an explicit auth rejection. Never log response bodies or headers."""
    attempts = (("Authorization", "Bearer " + token),
                ("Project-Access-Token", token))
    rejections = []
    for header, value in attempts:
        try:
            result = redeploy_once(service, environment, header, value)
        except HTTPError as error:
            error.close()
            if error.code in (401, 403):
                rejections.append(f"{header} HTTP {error.code}")
                continue
            raise SystemExit(f"Railway redeploy failed (HTTP {error.code}). "
                             "Check the API status and deployment configuration.") from None
        except (OSError, ValueError):
            raise SystemExit("Railway response unavailable or invalid. "
                             "Check deployment status before retrying.") from None
        if not isinstance(result, dict):
            raise SystemExit("Unexpected Railway response format.")
        data = result.get("data")
        accepted = isinstance(data, dict) and data.get("serviceInstanceRedeploy") is True
        errors = result.get("errors")
        if errors:
            if not accepted and isinstance(errors, list) and all(
                isinstance(item, dict) and isinstance(item.get("extensions"), dict)
                and item["extensions"].get("code") == "UNAUTHENTICATED" for item in errors
            ):
                rejections.append(f"{header} unauthenticated")
                continue
            raise SystemExit("Railway returned GraphQL errors. Check the service, "
                             "environment and token permissions before retrying.")
        if not accepted:
            raise SystemExit("Railway did not confirm the redeploy request.")
        print(f"Railway accepted the redeploy request via {header}. Verifying public files.")
        return
    raise SystemExit("Railway rejected both authentication methods ("
                     + ", ".join(rejections) + "). Check RAILWAY_API_TOKEN scope, "
                     "RAILWAY_SERVICE_ID and RAILWAY_ENVIRONMENT_ID.")


def main():
    token = os.getenv("RAILWAY_API_TOKEN", "").strip()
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
                print("Server version, health, readiness and client files verified")
                return
        except (OSError, ValueError):
            continue
    raise SystemExit("Railway release could not be verified")


if __name__ == "__main__":
    main()
