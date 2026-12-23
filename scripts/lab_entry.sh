#!/bin/sh
set -eu
test "${ORYSA_LAB_ONLY:-}" = 1
test "${RAILWAY_VOLUME_MOUNT_PATH:-}" = /lab-data
test "${RAILWAY_SERVICE_NAME:-}" = orysa-lab
test -d /lab-data
chown orysa:orysa /lab-data
chmod 700 /lab-data
exec runuser -u orysa -- python3 -u scripts/railway_lab.py
