# Backup: nightly archive + encrypted copy off the server

Two small shell scripts. If the server survives a bad night (a bad update, a damaged file), you lose at most a day. If the server itself is lost, the newest copy elsewhere can be up to a week old, because the laptop pulls weekly.

## `backup.sh` - nightly archive (02:00)

- Archives the stack's config, scripts, outputs and the scheduled-job files themselves (`/etc/cron.d`).
- Skips audio and video, which are large and can be re-created.
- **Private by default:** `umask 077` and `chmod 600`, because a backup can contain secrets such as `.env` files.
- **Honest result:** if `tar` hits a real error, the archive is renamed `*.failed`. The monitor looks for today's file by its normal name, so a broken backup raises an alert next morning instead of passing silently. ("A file changed while being read", which happens with live logs, still counts as usable.)
- Keeps 7 days.

## `offsite_export.sh` - encrypted copy (02:33)

- Encrypts the newest backup with a passphrase kept in a root-only file (a copy of the passphrase is stored away from the server).
- **Test-decrypts** the result before calling it good, then writes a dated success line the monitor checks.
- Keeps the 2 newest copies in a folder my laptop pulls from once a week, so a copy lives off the server.

## Run it

```
# /etc/cron.d/ai-boardroom-backup
0 2 * * * root /srv/ai-boardroom/backup/backup.sh
# /etc/cron.d/ai-boardroom-offsite
33 2 * * * root /srv/ai-boardroom/backup/offsite_export.sh
```

Both scripts run as root and are readable only by root. Adjust the paths in each script to your own layout. A backup is only real once you have restored from it: test a restore before you rely on it.
