#!/bin/sh
# run_briefing.sh - cron wrapper for briefing_pattern.py
#   e.g. /etc/cron.d/ai-boardroom-briefing:  43 5 * * * root /srv/ai-boardroom/briefing/run_briefing.sh
# Loads settings from a root-only .env file, so keys never appear on a command line
# or in the process list. If the briefing fails, a phone alert goes out through ntfy.
set -u
DIR=/srv/ai-boardroom/briefing
LOG=/srv/backups/ai-boardroom/briefing.log

set -a
. "$DIR/.env"
set +a

if ! /usr/bin/python3 -u "$DIR/briefing_pattern.py" >> "$LOG" 2>&1; then
  curl -s -d "Briefing failed - check briefing.log" "${NTFY_URL:-http://localhost:8091/alerts}" > /dev/null
fi
