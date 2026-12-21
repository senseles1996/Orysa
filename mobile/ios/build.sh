#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 ../prepare.py ios
plutil -lint Orysa/Info.plist
swiftc Orysa/Routes.swift RouteChecks.swift -o build/routes
build/routes
xcodegen generate
xcodebuild -quiet -project Orysa.xcodeproj -scheme Orysa -configuration Debug \
    -destination 'generic/platform=iOS Simulator' -derivedDataPath build/Derived \
    CODE_SIGNING_ALLOWED=NO build
app=build/Derived/Build/Products/Debug-iphonesimulator/Orysa.app
ditto -c -k --keepParent "$app" build/Orysa-simulator.zip
if [[ "${1:-}" == "--smoke" ]]; then
    device=$(xcrun simctl list devices available -j | python3 -c 'import json,sys
print(next(d["udid"] for group in json.load(sys.stdin)["devices"].values() for d in group if d["name"].startswith("iPhone")))')
    xcrun simctl bootstatus "$device" -b
    xcrun simctl install "$device" "$app"
    xcrun simctl launch "$device" app.orysa.mobile
    sleep 12
    xcrun simctl io "$device" screenshot build/launch.png
    xcrun simctl spawn "$device" launchctl list | grep 'app.orysa.mobile' | awk '$1 ~ /^[0-9]+$/ {ok=1} END{exit !ok}'
fi
