#!/bin/bash
# Start one review run as a transient systemd unit that receives the subscription token as a credential
# (readable only inside the unit). Usage: launch.sh <unit name> <review.py args...>
# Stop it: sudo systemctl stop <unit name>. Log: /mnt/data/code-review-ai/logs/<unit name>.log
set -euo pipefail
unit=$1; shift
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p /mnt/data/code-review-ai/logs
sudo -n systemd-run --unit="$unit" --uid="$(id -un)" --setenv=HOME=/mnt/data/code-review-ai/home \
  --property=LoadCredential=oauth:/etc/research-desk/creds/claude-oauth-token \
  --working-directory=/mnt/data/code-review-ai /bin/bash -c \
  "exec /usr/bin/python3.11 $here/review.py $* > /mnt/data/code-review-ai/logs/$unit.log 2>&1"
