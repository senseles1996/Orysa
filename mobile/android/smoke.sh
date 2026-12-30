#!/bin/bash
# Cold start from a launcher shortcut on a clean, signed-out CI emulator.
set -euo pipefail
cd "$(dirname "$0")"
adb shell settings put secure show_ime_with_hard_keyboard 0
adb shell input keyevent 82
source ../smoke_server.sh
# Android Emulator maps 10.0.2.2 to the loopback of its host.
adb shell wm size 720x1280
adb shell wm density 320
sleep 12
adb install -t build/Orysa-smoke.apk
component='app.orysa.mobile/.MainActivity'
adb logcat -c
echo "Launching shortcut"
adb shell am start -W -n "$component" -a app.orysa.mobile.messages
for i in {1..30}; do
    sleep 2
    pid=$(adb shell pidof app.orysa.mobile | tr -d '\r')
    if [[ -f "$state/form" && -n "$pid" ]] &&
       adb logcat -d --pid="$pid" -v raw -s OrysaSmoke:I | tr -d '\r' | grep -Fx 'login-form-visible' >/dev/null; then
        echo "WebView confirmed the rendered password field"
        adb exec-out screencap -p >build/login.png
        test -s build/login.png
        echo "Signed-out chat shortcut displayed the Orysa login form"
        exit 0
    fi
done
adb exec-out screencap -p >build/login.png
echo "The login form was not visible" >&2
exit 1
