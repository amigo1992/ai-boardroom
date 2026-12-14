#!/bin/sh
# Nightly backup, cron 02:00.
#  - Backs up the stack's config, scripts, briefings, dashboard and health archive.
#  - Backups are private (umask 077 + chmod 600): they can hold secrets such as .env files.
#  - Honest result: on a tar error the file is renamed *.failed, so the monitor's file check
#    alerts next morning.
umask 077
BACKUP_DIR="/srv/backups/ai-boardroom"
TIMESTAMP=$(date +%Y-%m-%d)
BACKUP_FILE="$BACKUP_DIR/backup-$TIMESTAMP.tar.gz"

tar -czf "$BACKUP_FILE" \
  --exclude='*.ogg' --exclude='*.oga' --exclude='*.opus' --exclude='*.mp3' --exclude='*.m4a' --exclude='*.wav' \
  --exclude='*.mp4' --exclude='*.mkv' --exclude='*.webm' --exclude='*.mov' --exclude='*.flac' \
  /srv/ai-boardroom/config \
  /etc/cron.d \
  /srv/ai-boardroom/scripts \
  /srv/ai-boardroom/briefings \
  /srv/ai-boardroom/dashboard \
  /srv/ai-boardroom/health-archive
STATUS=$?
chmod 600 "$BACKUP_FILE" 2>/dev/null

# GNU tar: exit 1 = a file changed while being read (live logs) - archive is usable;
# exit 2 or more = fatal (missing path, disk full).
if [ "$STATUS" -ge 2 ]; then
  mv "$BACKUP_FILE" "$BACKUP_FILE.failed"
  echo "$(date '+%Y-%m-%d %H:%M:%S') Backup FAILED (tar exit $STATUS): $BACKUP_FILE.failed"
else
  [ "$STATUS" -eq 1 ] && NOTE=" with warnings (a file changed while being read)" || NOTE=""
  echo "$(date '+%Y-%m-%d %H:%M:%S') Backup complete$NOTE: $BACKUP_FILE ($(du -h "$BACKUP_FILE" | cut -f1))"
  STATUS=0
fi

# Keep the 7 most recent good backups and the 3 most recent failed ones.
ls -t "$BACKUP_DIR"/backup-*.tar.gz 2>/dev/null | tail -n +8 | xargs rm -f
ls -t "$BACKUP_DIR"/backup-*.tar.gz.failed 2>/dev/null | tail -n +4 | xargs rm -f
exit "$STATUS"
