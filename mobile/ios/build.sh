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
xcodebuild -quiet -project Orysa.xcodeproj -scheme Orysa -configuration Release \
    -destination 'generic/platform=iOS' -derivedDataPath build/Derived \
    CODE_SIGNING_ALLOWED=NO build
app=build/Derived/Build/Products/Debug-iphonesimulator/Orysa.app
ditto -c -k --keepParent "$app" build/Orysa-simulator.zip
if [[ "${1:-}" == "--smoke" ]]; then
    device=$(xcrun simctl list devices available -j | python3 -c 'import json,sys
print(next(d["udid"] for group in json.load(sys.stdin)["devices"].values() for d in group if d["name"].startswith("iPhone")))')
    xcrun simctl bootstatus "$device" -b
    xcrun simctl install "$device" "$app"
    data=$(xcrun simctl get_app_container "$device" app.orysa.mobile data)
    rm -f "$data/tmp/login-ok"
    SIMCTL_CHILD_ORYSA_CHECK_LOGIN=1 xcrun simctl launch "$device" app.orysa.mobile
    for i in {1..30}; do
        if [[ -f "$data/tmp/login-ok" ]]; then break; fi
        sleep 2
    done
    xcrun simctl io "$device" screenshot build/launch.png
    test -f "$data/tmp/login-ok"
    echo "Signed-out chat shortcut displayed the Orysa login form"
fi
