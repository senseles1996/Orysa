"""Prepare a fresh IPv4 coturn host. No network calls or secret output."""
import argparse
from ipaddress import IPv4Address
import os
from pathlib import Path
import secrets


def policy():
    # Bind only IPv4 listeners and allocations. Never relay to internal peers.
    return """listening-port=3478
min-port=50000
max-port=50100
use-auth-secret
no-cli
no-tls
no-dtls
no-tcp-relay
no-software-attribute
no-multicast-peers
total-quota=80
max-bps=1000000
bps-capacity=20000000
denied-peer-ip=0.0.0.0-0.255.255.255
denied-peer-ip=10.0.0.0-10.255.255.255
denied-peer-ip=100.64.0.0-100.127.255.255
denied-peer-ip=127.0.0.0-127.255.255.255
denied-peer-ip=169.254.0.0-169.254.255.255
denied-peer-ip=172.16.0.0-172.31.255.255
denied-peer-ip=192.0.0.0-192.0.0.255
denied-peer-ip=192.168.0.0-192.168.255.255
denied-peer-ip=198.18.0.0-198.19.255.255
denied-peer-ip=224.0.0.0-255.255.255.255
denied-peer-ip=::-ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff
"""


def prepare(address, directory):
    ip = IPv4Address(address)
    if not ip.is_global or ip.is_multicast:
        raise ValueError("A public IPv4 assigned to the host is required")
    if not directory.is_absolute():
        raise ValueError("Use an absolute directory outside the checkout")
    directory.mkdir(mode=0o700, exist_ok=False)
    key = secrets.token_hex(32)
    config = (policy() + f"listening-ip={ip}\nrelay-ip={ip}\nrealm={ip}\n"
              f"static-auth-secret={key}\n")
    urls = ",".join(f"turn:{ip}:3478?transport={t}" for t in ("udp", "tcp"))
    for name, data in (
        ("turnserver.conf", config),
        ("railway.env", f"TURN_URL={urls}\nTURN_SHARED_SECRET={key}\n"),
    ):
        fd = os.open(directory / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as output:
            output.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("address")
    parser.add_argument("--directory", type=Path, default=Path("/etc/orysa-turn"))
    args = parser.parse_args()
    prepare(args.address, args.directory)
