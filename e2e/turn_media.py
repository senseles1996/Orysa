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


def run(protocol, runway_only=False, mobile=False):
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
        relay = subprocess.Popen(["turnserver", "-c", str(config)], cwd=tmp,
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
    options = parser.parse_args()
    run(options.transport, options.runway, options.mobile)
