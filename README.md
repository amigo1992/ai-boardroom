# AI Boardroom

A personal AI system that runs on a small computer in my home. I designed and directed it; I built it with AI as my engineering team.

> **In one sentence:** one AI assistant I talk to on my phone, a set of automatic daily jobs that read, summarise and file information for me, and a safety net that watches every job and backs up the data every night, all on hardware I own.

---

## What it is, in plain words

- **The home server.** A NAS ("network-attached storage") is a small, always-on computer that sits on a shelf at home, stores files and runs programs. Mine runs about 20 small services, each in its own sealed box (a "container"), so one breaking can't take down the others.
- **The assistant.** I talk to one AI agent through Telegram, like texting a person. It answers questions from my own notes and files, logs things for me and searches the web. The AI models themselves are rented by the minute from cloud providers; everything else (the code, the files, the memory) stays at home.
- **The daily jobs.** Scheduled programs run at fixed times without me: a morning research briefing, data collection, reminders, a weekly report. They are plain programs, not the chat assistant, so a moody AI can't break a deliverable.
- **The safety net.** A monitor checks every job's actual output each hour and only messages my phone when something is wrong. Every night the system's data and settings are backed up, and an encrypted copy goes to a second machine (my laptop).
- **Private access.** Nothing is open to the internet. My phone and laptop reach home over a private network (Tailscale), and the dashboard uses its own certificate and a login.

## What it does for me each day

| When | What happens |
|---|---|
| Early morning | A research briefing is waiting on my phone: what my sources said overnight, where they agree, what to watch. |
| All day | I ask the assistant questions, drop links to save for later, log notes by voice. |
| Every hour | The monitor checks 33 scheduled jobs. Silence means all is well. |
| Overnight | Backup of data and settings, then an encrypted copy for my laptop, then a test that the copy can be decrypted. |

## What it's like to use

A typical day. Made-up examples; my real messages stay private.

| When | Me | The system |
|---|---|---|
| Morning | | **Morning summary**, written overnight: 1) two of my sources expect rate cuts to come later than hoped; 2) three sources covered the same new AI chip; 3) a video I saved yesterday says the opposite of one of them. *Read: 3 newsletters, 2 videos, 41 messages.* |
| Driving | Voice note (0:42): "Idea for the garden: a planter that waters itself..." | Typed out and saved to **Notes > Home projects**. |
| Lunch | A YouTube link about cutting power bills | Saved. In short: 3 changes, the biggest saving is the hot water timer. Filed under **Research**. |
| Evening | "What did I decide about the new laptop?" | You chose to wait for the January sales, with a $1,500 limit. *(From my notes, 12 Nov)* |
| Rarely | | **Alert:** last night's backup didn't finish. Everything else is fine. |

## How it works

```mermaid
flowchart TB
    phone["My phone"]
    subgraph home["Home server (NAS)"]
        agent["AI assistant"]
        jobs["Daily jobs"]
        files[("Files = memory")]
        dash["Dashboard"]
        monitor["Monitor"]
        backup["Nightly backup"]
    end
    cloud["Cloud AI models"]
    offsite["Encrypted copy"]
    laptop["My laptop"]

    phone -- "private network" --> agent
    phone -- "private network" --> dash
    agent --> files
    jobs --> files
    files --> dash
    agent --> cloud
    jobs --> cloud
    monitor -. "checks" .-> jobs
    monitor -- "alerts" --> phone
    files --> backup
    backup --> offsite
    laptop -- "weekly pull" --> offsite
```

## What's in this repo

Five pieces, cleaned of anything personal. Each folder has its own README.

| Folder | What it shows |
|---|---|
| [`monitoring/`](monitoring/) | **"Green is silent."** An hourly monitor that judges each job by the evidence it leaves (a fresh output file, or a dated success line written only after the work is checked), not by whether it ran. A failing job alerts once a day at most, and the monitor flags any scheduled job that nobody is watching. |
| [`backup/`](backup/) | A nightly backup that admits failure (a broken archive is renamed `.failed`, so the monitor catches it), plus an encrypted copy for a second machine, test-decrypted every night. |
| [`briefing/`](briefing/) | The pattern behind my morning briefing: Python collects, the AI only writes, from a fixed template, with model fallback and a code-built footer that exposes a dead data source. |
| [`health-receiver/`](health-receiver/) | A tiny server that receives sleep and step data pushed from my phone and files it, unread, at home. |
| [`method/`](method/) | How one person runs AI as a build team: the documents, session routine and rules, as blank templates. |

## Design principles

1. **Scheduled outputs are plain programs, not agents.** The chat assistant is for conversation; anything that must arrive every day is a simple script on a timer.
2. **Files are the memory.** Every output is saved as a readable markdown file. Databases are only indexes; the files survive any rebuild.
3. **Python collects, the AI reasons.** Nothing predictable goes through an AI call.
4. **Fixed templates, code-built footers.** The AI fills a set structure; counts and status lines are written by code, so a broken data source shows up as "0" instead of a confident summary.
5. **Judge jobs by their evidence.** A job that merely ran proves nothing; a fresh output file, or a dated success line written only after the work is checked, does.
6. **Recovery is designed in.** Backups exist, are private, are copied off the server, and are tested.
7. **Swappable parts.** The agent framework and the AI model are separate layers; model lists live in settings, not code.

## How it was built

I am not a software engineer by training (my background is aerospace engineering and project work). I set the goals, made the design decisions and checked every result; AI assistants wrote most of the code under that direction.

- Over **60 build sessions** in 2026, each with one goal and one test.
- A written **decision log** with **500+ numbered decisions**, plus a register of open risks and a list of solved bugs so nothing gets debugged twice.
- Every change is verified by raw output (file hashes, diffs, logs), never by an AI's summary of what it did.

The method is in [`method/`](method/), with templates you can copy.

## What's not here, and why

The full system also handles private areas of my life (personal notes, health, finances). None of that private data is in this repo. The only health-related piece is `health-receiver/`, which is the plumbing that files incoming data; it contains no readings. Everything here was rewritten or cleaned with a scanner plus a line-by-line read before publishing. Paths are placeholders (`/srv/ai-boardroom/...`); secrets live only in `.env` files, which are never committed (see `.gitignore` and the `.env.example` files).

## Status and honest notes

- These are working examples from a live personal system, not a product or an installable kit.
- `briefing/` is a cleaned-up rewrite of the pattern, with made-up sources; the production version reads my own feeds.
- `health-receiver/` is new: plain HTTP, private network only, and the phone side's background reliability is still being tested.
- The investing side of my system is research and record-keeping only. Nothing here is financial advice.

## Built with

Hermes Agent by Nous Research (the chat assistant), Docker, Python, cron, Tailscale (private network), ntfy (phone alerts), Telegram (chat), OpenRouter (access to cloud AI models), and AI coding assistants. Thanks to the people behind them. None of their code is copied into this repo; they are tools the system runs on or calls, each under its own licence.

## Licence

MIT - see [LICENSE](LICENSE). Reuse anything here; keep the credit.
