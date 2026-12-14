#!/usr/bin/env python3
"""
briefing_pattern.py - the morning-briefing pipeline pattern from my AI Boardroom.

The idea: Python collects, the AI only writes.
  1. Read the source files (plain markdown on disk) for the time since the last run.
  2. Build ONE prompt from a fixed template (cheap models drift when they invent structure).
  3. Call the AI once, trying models in order. The model list lives in .env, not in code.
     A reply that is empty or was cut off counts as a failure, so the next model is tried.
  4. Add a footer built by code (message counts per source), never by the AI,
     so a dead collector shows up as "0 messages" instead of a confident summary.
  5. Save the briefing as markdown (files are the memory), then deliver it.
Exit code is non-zero on failure, so the cron wrapper can raise an alert.

A cleaned-up example based on my production pipeline; the sources here are made up.
Standard library only; Python 3.8+. Times use the server's own clock and time zone.

Source file format, one message per line:
  SOURCES_DIR/<source>/<YYYY-MM-DD>.md
  2026-12-12T18:40 | author | message text
"""
import datetime
import json
import os
import sys
import urllib.request

NL = chr(10)

SOURCES_DIR = os.environ.get("SOURCES_DIR", "/srv/ai-boardroom/sources")
BRIEFING_DIR = os.environ.get("BRIEFING_DIR", "/srv/ai-boardroom/briefings")
STATE_FILE = os.environ.get("BRIEFING_STATE_FILE", "/srv/ai-boardroom/briefing_state.json")
SOURCES = [s.strip() for s in os.environ.get("BRIEFING_SOURCES", "newsletter,analyst-chat,video-summaries").split(",") if s.strip()]
MODELS = [m.strip() for m in os.environ.get("BRIEFING_MODELS", "").split(",") if m.strip()]
IGNORE_PROVIDERS = [p.strip() for p in os.environ.get("BRIEFING_IGNORE_PROVIDERS", "").split(",") if p.strip()]
MAX_TOKENS = int(os.environ.get("BRIEFING_MAX_TOKENS", "16000"))
TIMEOUT = int(os.environ.get("BRIEFING_TIMEOUT", "300"))
API_URL = os.environ.get("AI_API_URL", "https://openrouter.ai/api/v1/chat/completions")
API_KEY = os.environ.get("AI_API_KEY", "")
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "")  # no default on purpose

TEMPLATE = """You are a research assistant writing a short morning briefing.
Use ONLY the material below. Do not invent facts, prices, names or quotes.
Write exactly these sections, in this order, as markdown:
## Top 3 things to know
## By source
## Where sources agree
## Open questions
If a section has nothing, write "Nothing today."

Material covers {window}.

{material}
"""


def log(msg):
    print(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " " + msg, flush=True)


def load_window(now):
    """From the last successful run to now; first run = the last 24 hours."""
    try:
        with open(STATE_FILE) as f:
            prev = datetime.datetime.fromisoformat(json.load(f)["last_run"]).astimezone()
    except (OSError, ValueError, KeyError):
        prev = now - datetime.timedelta(hours=24)
    return prev, now


def read_source(source, start, end):
    """Messages from one source inside the window, oldest first."""
    msgs = []
    day = start.date()
    while day <= end.date():
        path = os.path.join(SOURCES_DIR, source, day.isoformat() + ".md")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    parts = line.rstrip().split(" | ", 2)
                    if len(parts) != 3:
                        continue
                    try:
                        ts = datetime.datetime.fromisoformat(parts[0]).astimezone()  # naive = server local time
                    except ValueError:
                        continue
                    if start < ts <= end:
                        msgs.append((ts, parts[1], parts[2]))
        day += datetime.timedelta(days=1)
    return sorted(msgs)


def call_ai(prompt):
    """Try each model in order; return (text, model). An empty or cut-off reply is a failure."""
    errors = []
    for model in MODELS:
        body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": MAX_TOKENS}
        if IGNORE_PROVIDERS:
            body["provider"] = {"ignore": IGNORE_PROVIDERS}
        req = urllib.request.Request(
            API_URL,
            data=json.dumps(body).encode(),
            headers={"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                data = json.load(r)
            choice = data["choices"][0]
            text = (choice.get("message", {}).get("content") or "").strip()
            if choice.get("finish_reason") == "length":
                raise ValueError("reply was cut off (max_tokens reached)")
            if not text:
                raise ValueError("empty reply")
            return text, model
        except Exception as e:  # a failed model never stops the run; the next one is tried
            errors.append(model + ": " + str(e)[:200])
            log("model failed: " + errors[-1])
    raise RuntimeError("all models failed: " + " | ".join(errors))


def footer(counts, start, end, model):
    """Built by code, never by the AI: the heartbeat that catches a silent collector."""
    out = ["", "## Ingestion stats", "- Window: " + start.strftime("%d %b %H:%M") + " to " + end.strftime("%d %b %H:%M")]
    for source in SOURCES:
        out.append("- " + source + ": " + str(counts[source]) + " messages")
    out.append("- Model: " + model)
    return NL.join(out)


def save(text, day):
    """Write atomically: a crash mid-write never leaves half a briefing."""
    os.makedirs(BRIEFING_DIR, exist_ok=True)
    path = os.path.join(BRIEFING_DIR, day + ".md")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text + NL)
    os.replace(tmp, path)
    return path


def send_telegram(text):
    if not (TG_TOKEN and TG_CHAT):
        return
    if len(text) > 4000:
        text = text[:4000] + NL + "(cut here - the full briefing is saved on the server)"
    req = urllib.request.Request(
        "https://api.telegram.org/bot" + TG_TOKEN + "/sendMessage",
        data=json.dumps({"chat_id": TG_CHAT, "text": text}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()


def main():
    if not MODELS or not API_KEY:
        log("FAILED: BRIEFING_MODELS and AI_API_KEY must be set in .env")
        return 2
    start, end = load_window(datetime.datetime.now().astimezone())
    material, counts = [], {}
    for source in SOURCES:
        msgs = read_source(source, start, end)
        counts[source] = len(msgs)
        material.append("### " + source.upper())
        material.extend(ts.strftime("%d %b %H:%M") + " " + who + ": " + text for ts, who, text in msgs)
        material.append("")
    log("counts: " + ", ".join(s + "=" + str(counts[s]) for s in SOURCES))

    if sum(counts.values()) == 0:
        # Zero messages from every source is treated as a collector problem, not a quiet day.
        log("FAILED: no material in the window - check the collectors")
        return 1

    window = start.strftime("%Y-%m-%d %H:%M") + " to " + end.strftime("%Y-%m-%d %H:%M")
    text, model = call_ai(TEMPLATE.format(window=window, material=NL.join(material)))
    briefing = "# Morning briefing - " + end.strftime("%A %d %B %Y") + NL + NL + text + NL + footer(counts, start, end, model)
    path = save(briefing, end.date().isoformat())
    log("saved " + path)

    with open(STATE_FILE + ".tmp", "w") as f:
        json.dump({"last_run": end.isoformat()}, f)
    os.replace(STATE_FILE + ".tmp", STATE_FILE)

    send_telegram(briefing)
    log("Briefing: ok")  # dated success line, for a log_pattern check if you prefer one
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        log("FAILED: " + str(e))
        sys.exit(1)
