#!/usr/bin/env python3
"""Verify mixin structure has no method conflicts."""
import os
import re
from collections import defaultdict

def main():
    methods = defaultdict(list)
    for fname in os.listdir("mixins"):
        if not fname.endswith(".py") or fname == "__init__.py":
            continue
        with open(f"mixins/{fname}") as f:
            for m in re.finditer(r"^    def (\w+)\(", f.read(), re.M):
                name = m.group(1)
                if not name.startswith("__"):
                    methods[name].append(fname)

    conflicts = {n: fs for n, fs in methods.items() if len(set(fs)) > 1}
    if conflicts:
        print("CONFLICTS FOUND:")
        for n, fs in sorted(conflicts.items()):
            print(f"  {n}: {set(fs)}")
        return 1
    else:
        print(f"OK: {len(methods)} methods across mixins, no conflicts")
        return 0

if __name__ == "__main__":
    exit(main())
