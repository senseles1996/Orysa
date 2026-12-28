"""Run inside the private test container. No test relay ports are published."""
import argparse
import ipaddress
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import threading
import time
from unittest.mock import patch

from mobile_link import mobile_link
import direct_pair
import group_mesh
import shop_runway
from chat_flow import social_app
from relay_peer import local_relay
from turn_server import TurnHandler
from deploy.turn_host import policy


def check_admin_listeners():
    # In this isolated Linux namespace neither admin interface should be open.
    for path in (Path('/proc/net/tcp'), Path('/proc/net/tcp6')):
        if path.exists():
            for line in path.read_text().splitlines()[1:]:
                fields = line.split()
                if fields[3] == '0A' and int(fields[1].split(':')[-1], 16) in {5766, 8080}:
                    raise RuntimeError("Unexpected administrative listener in test namespace")


def run(protocol, runway_only=False, mobile=False, candidate=False):
    if mobile and (protocol != "udp" or runway_only):
        raise ValueError("Mobile simulation requires UDP and direct calls")
    address = ipaddress.IPv4Address(socket.gethostbyname(socket.gethostname()))
    if not address.is_private or address.is_loopback:
        raise RuntimeError("Expected a private container network")
    secret = secrets.token_hex(32)
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
        "TURN_URL": local_relay(protocol), "TURN_SHARED_SECRET": secret,
    }):
        root = Path(tmp)
        config = root / "turn.conf"
        # The listener is local. Relay allocations can exchange media only
        # with other allocations on the same container's private address.
        settings = policy().replace("listening-port=3478", "listening-port=3479") if mobile else policy()
        binary = "turnserver"
        if candidate:
            binary = "/opt/turnserver-4.19.2"
            version = subprocess.check_output([binary, "--version"], text=True).strip()
            if not version.startswith("4.19.2"):
                raise RuntimeError("Unexpected coturn test binary")
            # 4.18+ uses opt-in CLI and DTLS. Leave the host generator untouched.
            settings = "".join(line for line in settings.splitlines(True)
                               if line.strip() not in {"no-cli", "no-dtls"})
            if any(line.split("=")[0] in {"cli", "web-admin", "dtls"} for line in settings.splitlines()):
                raise RuntimeError("Test configuration must not opt in to admin or DTLS")
            print("Testing coturn", version, protocol, flush=True)
        config.write_text(settings + f"""listening-ip=127.0.0.1
relay-ip={address}
denied-peer-ip=0.0.0.0-255.255.255.255
allowed-peer-ip={address}
realm=orysa.test
static-auth-secret={secret}
{"no-udp" if protocol == "tcp" else "no-tcp"}
relay-threads=1
pidfile={root / 'turn.pid'}
userdb={root / 'turn.db'}
log-file=stdout
""")
        with patch.object(social_app, "SocialHandler", TurnHandler):
            server = social_app.make_server("127.0.0.1", 0, str(root / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        relay = subprocess.Popen([binary, "-c", str(config)], cwd=tmp,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if relay.poll() is not None:
                    raise RuntimeError("Local coturn process exited")
                try:
                    if protocol == "tcp":
                        with socket.create_connection(("127.0.0.1", 3478), timeout=.25):
                            break
                    else:
                        # STUN Binding request to the isolated test listener.
                        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
                            probe.settimeout(.25)
                            tx = secrets.token_bytes(12)
                            probe.sendto(bytes.fromhex("000100002112a442") + tx, ("127.0.0.1", 3479 if mobile else 3478))
                            reply = probe.recv(512)
                            if reply[:2] == b"\x01\x01" and reply[8:20] == tx:
                                break
                except OSError:
                    time.sleep(.1)
            else:
                raise TimeoutError("coturn did not start")
            check_admin_listeners()
            print("No CLI or web admin listener on 5766 or 8080", flush=True)
            if mobile:
                with mobile_link() as link:
                    direct_pair.check(server.server_port, relay=protocol, mobile=link)
                print("Video adaptation and audio delivery passed", flush=True)
                return
            if runway_only:
                shop_runway.check(server.server_port, str(root / "test.db"), relay=protocol)
                return
            direct_pair.check(server.server_port, relay=protocol)
            print("Direct call and ICE restarts passed using relay pairs", flush=True)
            group_mesh.check(server.server_port, relay=protocol)
            print("Three-party audio and departure passed using relay pairs", flush=True)
        finally:
            relay.terminate()
            server.shutdown()
            server.server_close()
            relay.wait(timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", choices=("udp", "tcp"), default="tcp")
    parser.add_argument("--runway", action="store_true")
    parser.add_argument("--mobile", action="store_true")
    parser.add_argument("--candidate", action="store_true")
    options = parser.parse_args()
    run(options.transport, options.runway, options.mobile, options.candidate)
