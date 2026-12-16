# Monitoring: "green is silent"

An hourly monitor for every scheduled job on the server. **No message means everything passed.** A message on my phone means something needs a look.

## The idea

Most job failures are silent: the script runs, prints "done", and writes nothing useful. So this monitor never treats "it ran" as success. It checks the **evidence** each job leaves: a fresh output file, or a dated success line that the job writes only after its work is checked (the off-site copy, for example, writes "ok" only after a test decryption passes):

| Check type | Passes when |
|---|---|
| `file` | A file exists at the expected path (with today's date filled in) and was modified recently enough. |
| `log_pattern` | The job's log contains its success line recently. With `"dated": true`, that line must also carry a fresh date, so an old "ok" from last week can't pass. |
| `container_running` | The named container is running. |
| `skip` | Not monitored, with the reason written down. |

Two extra rules make it trustworthy:
- **Sync check:** every scheduled job file in `/etc/cron.d/` must have an entry here. Add a new job without a check and the monitor tells you.
- **Once a day:** a failing job alerts at most once per day, so a real problem doesn't turn into a flood that gets ignored. The unmonitored-job warning is the exception: it repeats every hour until the missing entry is added.

Alerts go to [ntfy](https://ntfy.sh), a small self-hosted push service, on purpose **not** to the chat app the system also uses: the alarm should not depend on the thing it watches.

## Files

- `meta_alert.py` - the monitor (Python standard library only).
- `jobs.example.json` - five example jobs covering the three check types; the backup, off-site and briefing job names match the cron file names in the other folders' READMEs. Copy it to `jobs.json` next to the script and describe your own jobs.

## Run it

```
# /etc/cron.d/ai-boardroom-meta-alert
0 * * * * root /usr/bin/python3 -u /srv/ai-boardroom/monitoring/meta_alert.py >> /srv/backups/ai-boardroom/meta-alert.log 2>&1
```

- Job names in `jobs.json` should match your cron file names, so the sync check can pair them.
- Set the server's clock to your local time zone: `check_after` times are local.
- Known gap, by choice: nothing watches the watcher. If the monitor itself dies, nothing alerts you, so silence can also mean the monitor is down. Glance at its log now and then.
- An alert counts as sent only when ntfy accepts it (HTTP 2xx). If ntfy is down or refuses it, the job is not marked, the next hourly run tries again, and the log's summary line says how many alerts were not delivered. (This was a known gap until December 2026.)
