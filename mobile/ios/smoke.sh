#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
app=build/Derived/Build/Products/Debug-iphonesimulator/Orysa.app
test -d "$app"
device=$(xcrun simctl list devices available -j | python3 -c 'import json,sys
print(next(d["udid"] for group in json.load(sys.stdin)["devices"].values() for d in group if d["name"].startswith("iPhone")))')
source ../smoke_server.sh
echo "Booting iPhone simulator"
xcrun simctl bootstatus "$device" -b
echo "Preparing local simulator copy"
# Limit local networking to the disposable simulator copy.
ditto "$app" "$state/Orysa.app"
plutil -insert NSAppTransportSecurity -json '{"NSAllowsLocalNetworking":true}' "$state/Orysa.app/Info.plist"
echo "Installing simulator app"
xcrun simctl install "$device" "$state/Orysa.app"
data=$(xcrun simctl get_app_container "$device" app.orysa.mobile data)
rm -f "$data/tmp/login-ok"
echo "Opening the Messages shortcut"
SIMCTL_CHILD_ORYSA_CHECK_LOGIN=1 xcrun simctl launch "$device" app.orysa.mobile
for i in {1..60}; do
    if [[ -f "$data/tmp/login-ok" ]]; then break; fi
    sleep 2
done
xcrun simctl io "$device" screenshot build/launch.png
if [[ ! -f "$data/tmp/login-ok" || ! -f "$state/form" ]]; then
    echo "::error::Simulator did not confirm the signed-out chat route. Check the loopback server and launch.png."
    exit 1
fi
echo "Signed-out chat shortcut displayed the Orysa login form"
