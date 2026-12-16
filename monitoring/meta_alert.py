#!/usr/bin/env python3
"""
meta_alert.py — AI Boardroom scheduled-task health monitor.
Runs hourly via cron. Checks each job in jobs.json
against its expected output. Fires ntfy alert on failure.
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime

# ── Config ────────────────────────────────────────────────────────────────────

SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH  = os.path.join(SCRIPT_DIR, "jobs.json")
STATE_PATH   = os.path.join(SCRIPT_DIR, ".meta_alert_state.json")
NTFY_URL     = "http://localhost:8091/alerts"
CRON_DIR     = "/etc/cron.d"
LOG_TAIL     = 50          # lines to grep for log_pattern checks
DOCKER_BIN   = "/usr/local/bin/docker"   # full path, never bare 'docker'

# Times are the server's local time, which may include daylight saving.
# Use the system local time directly; the server clock is set to the local time zone.
# This avoids any third-party timezone dependency on Python 3.8.

# ── Helpers ───────────────────────────────────────────────────────────────────

def now_local():
    """Return the current local time from the server's system clock."""
    return datetime.now()


def today_str():
    return now_local().strftime("%Y-%m-%d")


def current_weekday():
    """ISO weekday: Mon=1, Sun=7."""
    return now_local().isoweekday()


def current_hhmm():
    """Current time as 'HH:MM' string in local time."""
    return now_local().strftime("%H:%M")


def substitute_date(path):
    return path.replace("{YYYY-MM-DD}", today_str())


def after_check_time(check_after):
    """Return True if we are at or past the check_after time today."""
    if check_after is None:
        return True
    return current_hhmm() >= check_after


def file_fresh(path, freshness_min):
    """Return (ok, reason). File must exist and mtime within freshness_min."""
    if not os.path.exists(path):
        return False, f"file missing: {path}"
    age_min = (now_local().timestamp() - os.path.getmtime(path)) / 60
    if age_min > freshness_min:
        return False, f"file stale ({int(age_min)} min old, limit {freshness_min} min): {path}"
    return True, None


def log_has_pattern(log_path, pattern, freshness_min, dated=False):
    """
    Return (ok, reason).
    1. Check log mtime is within freshness_min.
    2. Grep last LOG_TAIL lines for pattern.
    """
    if not os.path.exists(log_path):
        return False, f"log missing: {log_path}"

    age_min = (now_local().timestamp() - os.path.getmtime(log_path)) / 60
    if age_min > freshness_min:
        return False, f"log stale ({int(age_min)} min old, limit {freshness_min} min): {log_path}"

    try:
        result = subprocess.run(
            ["tail", f"-{LOG_TAIL}", log_path],
            capture_output=True, text=True, timeout=10
        )
        lines = result.stdout
    except Exception as e:
        return False, f"could not read log: {e}"

    if not re.search(pattern, lines):
        last_line = lines.strip().splitlines()[-1] if lines.strip() else "(empty)"
        return False, f"pattern not found in last {LOG_TAIL} lines. Last line: {last_line}"

    # A job with "dated": true passes only if its last success line has a date within freshness_min
    if dated:
        hits = [x for x in lines.splitlines() if re.search(pattern, x)]
        m = re.search(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})", hits[-1]) if hits else None
        if not m:
            return False, "dated check: no date on the last success line: " + (hits[-1][:120] if hits else "(none)")
        when = datetime.strptime(m.group(1) + " " + m.group(2), "%Y-%m-%d %H:%M")
        age_line = (now_local().replace(tzinfo=None) - when).total_seconds() / 60
        if age_line > freshness_min:
            return False, f"last success line is {int(age_line)} min old (limit {freshness_min} min): {hits[-1][:120]}"

    return True, None


def container_running(name):
    """Return (ok, reason). Container must appear in docker ps."""
    try:
        result = subprocess.run(
            [DOCKER_BIN, "ps", "--format", "{{.Names}}"],
            capture_output=True, text=True, timeout=10
        )
        running = result.stdout.strip().splitlines()
    except Exception as e:
        return False, f"docker ps failed: {e}"

    if name not in running:
        return False, f"container '{name}' not in docker ps"
    return True, None


def load_state():
    """Load alert state. Returns dict of {job_name: date_last_alerted}."""
    try:
        with open(STATE_PATH) as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state):
    try:
        with open(STATE_PATH, "w") as f:
            json.dump(state, f)
    except Exception as e:
        print(f"  [state] could not save state: {e}", file=sys.stderr)


def already_alerted_today(state, job_name):
    """Return True if we already fired an alert for this job today."""
    return state.get(job_name) == today_str()


def mark_alerted(state, job_name):
    state[job_name] = today_str()


def clear_resolved(state, job_name):
    """Clear state for a job that is now passing — allows re-alert if it fails again tomorrow."""
    state.pop(job_name, None)


UNDELIVERED = []  # jobs whose alert ntfy did not accept this run


def fire_alert(job_name, reason):
    """Send ntfy alert for a failed job. Return True only if ntfy accepted it (HTTP 2xx)."""
    body = f"[META] {job_name} missed\n{reason}"
    try:
        r = subprocess.run(
            [
                "curl", "-s",
                "-o", "/dev/null",
                "-w", "%{http_code}",
                "-H", f"Title: Cron job missed: {job_name}",
                "-H", "Priority: high",
                "-H", "Tags: warning,clock",
                "-d", body,
                NTFY_URL
            ],
            capture_output=True, text=True, timeout=10
        )
    except Exception as e:
        print(f"  [alert failed] could not run curl: {e}")
        UNDELIVERED.append(job_name)
        return False
    code = (r.stdout or "").strip()
    if r.returncode == 0 and code.startswith("2"):
        return True
    print(f"  [alert failed] ntfy did not accept it: curl exit {r.returncode}, HTTP {code or 'none'}")
    UNDELIVERED.append(job_name)
    return False


def sync_check(config):
    """
    Warn if cron files exist in /etc/cron.d/ that aren't in the job config.
    Exempt: DSM internal crons, the meta-alert itself, and explicit exemptions.
    """
    exempt = set(config.get("exempt_from_sync_check", []))
    exempt.add("ai-boardroom-meta-alert")

    try:
        cron_files = set(os.listdir(CRON_DIR))
    except Exception as e:
        print(f"[sync_check] could not list {CRON_DIR}: {e}", file=sys.stderr)
        return

    # DSM internal crons — always exclude
    dsm_prefix = ("synosched.",)
    cron_files = {f for f in cron_files if not any(f.startswith(p) for p in dsm_prefix)}

    known_jobs = set(config["jobs"].keys()) | exempt
    unmonitored = cron_files - known_jobs

    if unmonitored:
        body = "Cron files exist with no jobs.json entry:\n" + "\n".join(sorted(unmonitored))
        print(f"[sync_check] WARN: {body}")
        try:
            subprocess.run(
                [
                    "curl", "-s",
                    "-H", "Title: Meta-alert: unmonitored cron jobs found",
                    "-H", "Priority: default",
                    "-H", "Tags: warning",
                    "-d", body,
                    NTFY_URL
                ],
                timeout=10
            )
        except Exception as e:
            print(f"[sync_check] alert failed: {e}", file=sys.stderr)
    else:
        print("[sync_check] OK — all cron files accounted for")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print(f"[meta_alert] starting at {now_local().strftime('%Y-%m-%d %H:%M')} (server local time)")

    # Load config
    try:
        with open(CONFIG_PATH) as f:
            config = json.load(f)
    except Exception as e:
        print(f"[meta_alert] FATAL: could not load config: {e}", file=sys.stderr)
        sys.exit(1)

    # Sync check — flag any cron file not in config
    sync_check(config)

    # Load alert state — tracks which jobs have already been alerted today
    state = load_state()
    today_weekday = current_weekday()
    failures = []

    for job_name, job in config["jobs"].items():
        check_type = job.get("check_type")

        # Skip explicitly skipped jobs
        if check_type == "skip":
            print(f"  [{job_name}] SKIP")
            continue

        # Weekly jobs — only evaluate on the right day
        on_days = job.get("on_days", [])
        if on_days and today_weekday not in on_days:
            print(f"  [{job_name}] skip (not today — weekday {today_weekday}, runs on {on_days})")
            continue

        # check_after gate — don't evaluate before the job is expected to have run
        check_after = job.get("check_after")
        if not after_check_time(check_after):
            print(f"  [{job_name}] skip (before check_after {check_after}, now {current_hhmm()})")
            continue

        # Run the check
        ok = False
        reason = "unknown check type"

        if check_type == "file":
            path = substitute_date(job["path"])
            ok, reason = file_fresh(path, job["freshness_min"])

        elif check_type == "log_pattern":
            ok, reason = log_has_pattern(
                job["log_path"], job["pattern"], job["freshness_min"], job.get("dated", False)
            )

        elif check_type == "container_running":
            ok, reason = container_running(job["container"])

        else:
            reason = f"unknown check_type '{check_type}'"

        if ok:
            print(f"  [{job_name}] OK")
            clear_resolved(state, job_name)
        else:
            if already_alerted_today(state, job_name):
                print(f"  [{job_name}] FAIL — {reason} (alert suppressed — already fired today)")
            else:
                print(f"  [{job_name}] FAIL — {reason} (alerting)")
                failures.append((job_name, reason))
                if fire_alert(job_name, reason):
                    mark_alerted(state, job_name)
                else:
                    print(f"  [{job_name}] alert NOT delivered - not marked as sent; retries next run")

    # Save state
    save_state(state)

    # Summary
    if failures:
        sent = len(failures) - len(UNDELIVERED)
        print(f"\n[meta_alert] {len(failures)} new failure(s) — {sent} alert(s) sent, {len(UNDELIVERED)} NOT delivered (retry next run).")
    else:
        print(f"\n[meta_alert] all checks passed (no new alerts).")


if __name__ == "__main__":
    main()
