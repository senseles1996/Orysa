#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
# Use an explicit build number for distribution. Local and CI builds stay unsigned.
number=${ORYSA_BUILD_NUMBER:-${GITHUB_RUN_NUMBER:-1}}
if [[ ! "$number" =~ ^[1-9][0-9]*$ ]]; then
    echo "Expected a positive integer ORYSA_BUILD_NUMBER" >&2
    exit 2
fi
python3 -m unittest discover -s . -p test_check_release.py
# Use the hosted runner's Xcode 26 when its default still targets an older SDK.
if [[ -z "${DEVELOPER_DIR:-}" && "${GITHUB_ACTIONS:-}" == true &&
      -d /Applications/Xcode_26.3.app/Contents/Developer ]]; then
    export DEVELOPER_DIR=/Applications/Xcode_26.3.app/Contents/Developer
fi
xcodebuild -version
sdk=$(xcrun --sdk iphoneos --show-sdk-version)
if [[ ! "$sdk" =~ ^[0-9]+([.][0-9]+)*$ ]] || (( ${sdk%%.*} < 26 )); then
    echo "Select Xcode 26 or newer with the iOS 26 SDK or newer" >&2
    exit 2
fi
python3 ../prepare.py ios
plutil -lint Orysa/Info.plist
swiftc Orysa/Routes.swift RouteChecks.swift -o build/routes
build/routes
xcodegen generate
xcodebuild -quiet -project Orysa.xcodeproj -scheme Orysa -configuration Debug \
    -destination 'generic/platform=iOS Simulator' -derivedDataPath build/Derived \
    CURRENT_PROJECT_VERSION="$number" CODE_SIGNING_ALLOWED=NO build
xcodebuild -quiet -project Orysa.xcodeproj -scheme Orysa -configuration Release \
    -destination 'generic/platform=iOS' -derivedDataPath build/Derived \
    CURRENT_PROJECT_VERSION="$number" CODE_SIGNING_ALLOWED=NO build
python3 check_release.py build/Derived/Build/Products/Release-iphoneos/Orysa.app "$number"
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
