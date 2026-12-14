# [Project name] - Core

_Read in full at the start of every session, with the solved-bugs list and the kickoff. Nothing else is read at the start. Keep under ~40 KB. Changed only by targeted section edits at wrap-up. Last updated: [session N, date]._

**Sections:** 1 Purpose · 2 Principles · 3 Live priorities · 4 System at a glance · 5 Monitoring · 6 Binding rules · 7 Counters · 8 Where history lives

---

## 1. Purpose

- **The vision:** [one paragraph: what you are building and why]
- **Definition of done:** [3-8 testable rows, e.g. "D1: briefing by 06:00, 14 days in a row"]
- An idea gets a number only if it serves a row above; everything else goes to a "someday" list.

## 2. Design principles (decided - change only with a written reason)

1. [Principle] - [one line why]
2. ...

## 3. Live priorities

_Tiers: P1 = something committed is broken · P2 = makes a part do its job · P3 = improves something that works._

- **P1:** [none / item]
- **Next session's goal:** [one goal, one test]
- **Dated checks:** [date: what to check]
- **Not confirmed yet [verify]:** [claims nobody has checked on disk]

## 4. System at a glance

| Part | Where / port | What it does | Decision refs |
|---|---|---|---|
| [service] | [path, port] | [one line] | [D12, D40] |

| Time | Scheduled job | Notes |
|---|---|---|
| [02:00] | [backup] | [log path, success line] |

## 5. Monitoring

- How failures reach you, and what silence means.
- Known gaps (written down on purpose).

## 6. Binding rules

_Numbers are permanent; cite as "Rule N"._

1. [e.g. An AI's summary is not verification; raw output is.]
2. [e.g. One command at a time, saying where it runs.]
3. [e.g. Never paste a secret into a chat.]

## 7. Counters

| Counter | Last used | Next |
|---|---|---|
| Decision | D[n] | D[n+1] |
| Idea | #[n] | #[n+1] |
| Risk | R[n] | R[n+1] |
| Rule | [n] | [n+1] |

## 8. Where history lives

- Session logs: [file names]; search them for an exact ID (`| D123 |`), never read them whole.
- Solved bugs: [file name].
