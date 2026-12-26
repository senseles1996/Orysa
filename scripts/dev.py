#!/usr/bin/env python3
"""Development helpers for Orysa."""
import sys

def count_routes():
    with open("app.py") as f:
        content = f.read()
    exact = content.count('router.add("')
    patterns = content.count("router.add_pattern")
    print(f"Exact routes: {exact}")
    print(f"Pattern routes: {patterns}")
    print(f"Total: {exact + patterns}")

def show_help():
    print("Orysa dev helpers:")
    print("  python3 scripts/dev.py routes   - count registered routes")
    print("  python3 scripts/architecture.py - full overview")
    print("  python3 scripts/verify_mixins.py - check conflicts")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "routes":
        count_routes()
    else:
        show_help()
