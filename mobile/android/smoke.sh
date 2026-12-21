#!/bin/bash
# Uses an empty CI emulator. Only visit public pages and the signed-out chat shortcut.
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
image='system-images;android-35;google_apis;x86_64'
sdkmanager "$image" emulator platform-tools >/dev/null
echo no | avdmanager create avd --name orysa --package "$image" --force
emulator -avd orysa -no-window -no-snapshot -noaudio -no-boot-anim -gpu swiftshader_indirect >build/boot.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
timeout 130 adb wait-for-device
timeout 180 bash -c 'until adb shell getprop sys.boot_completed | grep -q 1; do sleep 2; done'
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
adb shell pidof app.orysa.mobile || adb logcat -b crash -d
echo "The login form was not visible" >&2
exit 1
