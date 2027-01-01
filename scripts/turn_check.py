"""Run on the configured host. No credentials, relay URLs or account IDs in output."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import managed_turn
import providers
from turn_server import issue_turn


def check(probe=False):
    if providers.turn_config():
        provider = "coturn"
    elif managed_turn.config():
        provider = "Cloudflare"
    else:
        print("TURN unavailable: configure TURN_URL and TURN_SHARED_SECRET or CF_TURN_KEY_ID and CF_TURN_API_TOKEN")
        return 2
    if not probe:
        print(provider, "configured. Issuance and media connectivity not checked.")
        return 0
    result = issue_turn()
    if not result:
        print(provider, "credential issuance failed")
        return 1
    print(provider, "temporary credentials generated. Relay-only audio still needs verification.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", action="store_true", help="request one temporary credential")
    sys.exit(check(parser.parse_args().probe))
