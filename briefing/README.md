# Briefing: the morning-briefing pattern

Every morning a research briefing lands on my phone before I wake up. This folder shows the pattern behind it as a small example (Python 3.8+, standard library only). **The sources here are made up**; my production version reads my own feeds. It was tested end to end with made-up sources and a stand-in AI endpoint: model fallback, saving, the run window and the zero-material failure behave as described.

## The pattern

```
source files (markdown, one message per line)
        |  Python reads only the time since the last run
        v
ONE prompt from a fixed template  -->  AI model 1 --(empty or cut off?)--> model 2 --> ...
        |
        v
briefing text + footer built by code (message counts per source)
        |
        v
saved as markdown (the memory)  -->  sent to my phone  -->  "Briefing: ok" in the log
```

Why each part is there:
- **Python collects, the AI only writes.** Reading files and counting messages is predictable work; it never goes through an AI call.
- **Fixed template.** Cheaper models drift when they invent structure. A fixed set of headings makes the output reliable and comparable day to day.
- **Model fallback from settings.** The model list lives in `.env`. A reply that is empty or was cut off counts as a failure, and the next model is tried. (An empty reply still comes back as "success" from the API, so it has to be checked.)
- **Code-built footer.** The AI never writes the source counts. If a data collector dies, the footer says "0 messages" instead of the AI writing a confident summary of nothing.
- **Zero material = failure.** If every source is empty, the run fails and an alert goes out: that's almost always a broken collector, not a quiet day.
- **Saved as a file first, then delivered.** A failed send never loses the briefing.

## Files

- `briefing_pattern.py` - the pipeline (Python standard library only).
- `run_briefing.sh` - the cron wrapper. It loads settings from a root-only `.env`, so keys never appear on a command line, and sends an ntfy alert if the run fails.
- `.env.example` - every setting, no secrets.

## Run it

```
cp .env.example .env && chmod 600 .env    # then fill it in
# /etc/cron.d/ai-boardroom-briefing
43 5 * * * root /srv/ai-boardroom/briefing/run_briefing.sh
```

Not financial advice: this is a reading and summarising tool.
