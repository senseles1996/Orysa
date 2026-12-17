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

import direct_pair
import group_mesh
from chat_flow import social_app
from relay_peer import local_relay
from turn_server import TurnHandler


def run(protocol):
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
        config.write_text(f"""listening-ip=127.0.0.1
listening-port=3478
relay-ip={address}
min-port=50000
max-port=50100
denied-peer-ip=0.0.0.0-255.255.255.255
allowed-peer-ip={address}
realm=orysa.test
use-auth-secret
static-auth-secret={secret}
no-tls
no-dtls
no-cli
no-multicast-peers
{"no-udp" if protocol == "tcp" else "no-tcp"}
no-tcp-relay
no-software-attribute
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
                            probe.sendto(bytes.fromhex("000100002112a442") + tx, ("127.0.0.1", 3478))
                            reply = probe.recv(512)
                            if reply[:2] == b"\x01\x01" and reply[8:20] == tx:
                                break
                except OSError:
                    time.sleep(.1)
            else:
                raise TimeoutError("coturn did not start")
            direct_pair.check(server.server_port, relay=protocol, mode="audio")
            print("Two-way voice energy and ICE restarts passed using relay pairs", flush=True)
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
    run(parser.parse_args().transport)
