# Sourced from mobile/{android,ios}/smoke.sh.
state=$(mktemp -d)
echo "Starting isolated Orysa server"
python3 -u ../smoke_server.py "$state" &
server_pid=$!
cleanup_smoke() {
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
    rm -rf "$state"
}
trap cleanup_smoke EXIT
for tick in {1..180}; do
    kill -0 "$server_pid"
    if [[ -f "$state/ready" ]]; then break; fi
    sleep 1
done
if [[ ! -f "$state/ready" ]]; then echo "::error::Local server did not start in 180s"; exit 1; fi
echo "Orysa server ready"
