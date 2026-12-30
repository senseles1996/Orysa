#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 ../prepare.py android
mkdir -p build/routes
javac -d build/routes src/main/java/app/orysa/mobile/Routes.java RouteChecks.java
java -ea -cp build/routes app.orysa.mobile.RouteChecks
gradle --no-daemon assembleDebug assembleSmoke
cp build/outputs/apk/smoke/*-smoke.apk build/Orysa-smoke.apk
cp build/outputs/apk/debug/*-debug.apk build/Orysa-debug.apk
"$ANDROID_HOME/build-tools/36.0.0/apksigner" verify --verbose build/Orysa-debug.apk
