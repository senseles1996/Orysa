"""Feature flags Orysa: ORYSA_FLAGS=ar_tryon,games (вимкнено за замовчуванням)."""
import os

def enabled(name: str) -> bool:
    return name in {f.strip() for f in os.environ.get("ORYSA_FLAGS", "").split(",")}
