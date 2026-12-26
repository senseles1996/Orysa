#!/bin/bash
# Cold start from a launcher shortcut on a clean, signed-out CI emulator.
set -euo pipefail
cd "$(dirname "$0")"
adb shell settings put secure show_ime_with_hard_keyboard 0
adb shell input keyevent 82
# Emulator boot can finish before the first working network is available.
adb shell svc wifi enable
for i in {1..20}; do
    if adb shell dumpsys connectivity | grep -F 'VALIDATED' >/dev/null; then break; fi
    sleep 2
done
adb install -t build/Orysa-debug.apk
component='app.orysa.mobile/.MainActivity'
for attempt in 1 2; do
    adb shell am start -W -n "$component" -a app.orysa.mobile.messages
    for i in {1..6}; do
        sleep 3
        adb shell pidof app.orysa.mobile
        timeout 12 adb shell uiautomator dump /sdcard/view.xml >/dev/null || continue
        adb exec-out cat /sdcard/view.xml >build/view.xml
        if grep -q 'android.webkit.WebView' build/view.xml && grep -q 'android.widget.EditText' build/view.xml; then
            adb exec-out screencap -p >build/login.png
            echo "Signed-out chat shortcut displayed the Orysa login form"
            exit 0
        fi
        # A short connectivity failure is recoverable. Reopen only this read-only route.
        if grep -q 'Спробувати ще' build/view.xml && (( i >= 4 )); then break; fi
    done
done
adb exec-out screencap -p >build/login.png
echo "The login form was not visible" >&2
exit 1
