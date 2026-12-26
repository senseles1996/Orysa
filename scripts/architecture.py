#!/usr/bin/env python3
"""Print architecture overview of Orysa mixins and routes."""
import os
import re

def main():
    print("=== Orysa Architecture Overview ===\n")
    print("Mixins:")
    total_methods = 0
    for fname in sorted(os.listdir("mixins")):
        if not fname.endswith(".py") or fname == "__init__.py":
            continue
        with open(f"mixins/{fname}") as f:
            content = f.read()
        methods = len(re.findall(r"^    def \w+\(", content, re.M))
        lines = len(content.splitlines())
        total_methods += methods
        print(f"  {fname:20} {methods:3} methods, {lines:5} lines")
    print(f"\nTotal: {total_methods} methods in mixins")
    
    with open("app.py") as f:
        app = f.read()
    print(f"\nRoutes registered: {app.count('router.add')}")
    print(f"app.py lines: {len(app.splitlines())}")

if __name__ == "__main__":
    main()
