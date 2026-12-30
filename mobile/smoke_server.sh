# Sourced from mobile/{android,ios}/smoke.sh after emulator startup.
state=$(mktemp -d)
python3 ../smoke_server.py "$state" &
server_pid=$!
cleanup_smoke() {
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
    if [[ "${reverse_installed:-}" == yes ]]; then adb reverse --remove tcp:18761 || true; fi
    rm -rf "$state"
}
trap cleanup_smoke EXIT
for tick in {1..60}; do
    kill -0 "$server_pid"
    if [[ -f "$state/ready" ]]; then break; fi
    sleep 1
done
test -f "$state/ready"
