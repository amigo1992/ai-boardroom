#!/bin/sh
# offsite export: encrypt the newest nightly backup into the user's home folder for the weekly laptop pull.
# Root only. Passphrase: /srv/backups/ai-boardroom/offnas/.pass (root 600; a copy of the passphrase is kept off the server).
# Success line for the monitor: '<date time> Offnas: ok <date> ...'
SRC=/srv/backups/ai-boardroom
PASS=$SRC/offnas/.pass
OUT=/home/youruser/offnas
OWNER=youruser:youruser
LOG=$SRC/offnas.log
KEEP=2
ts() { date '+%Y-%m-%d %H:%M:%S'; }
fail() { echo "$(ts) Offnas: FAILED $1" >> "$LOG"; exit 1; }
[ -s "$PASS" ] || fail 'no passphrase file'
NEW=$(ls -1t $SRC/backup-*.tar.gz 2>/dev/null | head -n 1)
[ -n "$NEW" ] || fail 'no backup file'
[ -n "$(find "$NEW" -mmin -1560)" ] || fail "newest backup older than 26 h: $NEW"
mkdir -p "$OUT" && chown "$OWNER" "$OUT" && chmod 700 "$OUT" || fail 'cannot make output folder'
DEST="$OUT/$(basename "$NEW").enc"
TMP="$DEST.tmp"
openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass file:"$PASS" -in "$NEW" -out "$TMP" || { rm -f "$TMP"; fail 'encrypt'; }
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass file:"$PASS" -in "$TMP" | tar -tzf - > /dev/null || { rm -f "$TMP"; fail 'decrypt test'; }
mv "$TMP" "$DEST" || fail 'rename'
( cd "$OUT" && sha256sum "$(basename "$DEST")" > "$(basename "$DEST").sha256" ) || fail 'sha256'
chown "$OWNER" "$DEST" "$DEST.sha256" && chmod 600 "$DEST" "$DEST.sha256"
ls -1t "$OUT"/backup-*.tar.gz.enc | tail -n +$((KEEP + 1)) | while read -r f; do rm -f "$f" "$f.sha256"; done
echo "$(ts) Offnas: ok $(date +%Y-%m-%d) $(basename "$DEST") $(du -h "$DEST" | cut -f1)" >> "$LOG"
