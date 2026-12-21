#!/bin/bash
# Uses an empty CI emulator. Only visit public pages and the signed-out chat shortcut.
set -euo pipefail
cd "$(dirname "$0")"
adb shell settings put secure show_ime_with_hard_keyboard 0
adb shell input keyevent 82
adb install -t build/Orysa-debug.apk
component='app.orysa.mobile/.MainActivity'
adb shell am start -W -n "$component"
sleep 10
adb shell pidof app.orysa.mobile
adb shell am start -W -n "$component" -a app.orysa.mobile.messages
for i in {1..10}; do
    sleep 4
    adb shell uiautomator dump /sdcard/view.xml >/dev/null || continue
    adb exec-out cat /sdcard/view.xml >build/view.xml
    if grep -q 'android.webkit.WebView' build/view.xml && grep -q 'android.widget.EditText' build/view.xml; then
        adb exec-out screencap -p >build/login.png
        echo "Signed-out chat shortcut displayed the Orysa login form"
        exit 0
    fi
done
adb exec-out screencap -p >build/login.png
adb shell pidof app.orysa.mobile || adb logcat -b crash -d
echo "The login form was not visible" >&2
exit 1
