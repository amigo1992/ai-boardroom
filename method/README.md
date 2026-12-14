# Method: running AI as a build team

I direct; AI assistants do most of the writing and coding. Over 60+ sessions this needed a method, because an AI assistant forgets everything between conversations and will confidently report work it didn't do. This is the method, with blank templates in [`templates/`](templates/).

## The problem it solves

| Problem | What happens without a method |
|---|---|
| No memory between sessions | Every session re-explains the system, or works from stale facts. |
| Confident summaries | "Done, all tests pass" when nothing ran. |
| Re-debugging | The same bug gets investigated three times in three weeks. |
| Scope creep | A session starts on one thing and ends on five half-things. |
| Secrets | A key gets pasted into a chat. |

## The documents

| Document | What it is | Size rule |
|---|---|---|
| **Core** ([template](templates/core_template.md)) | The one document every session reads in full: purpose, principles, current priorities, system at a glance, binding rules, counters. | Kept under ~40 KB, so reading it never crowds out the work. |
| **Solved bugs** | One line per bug: symptom, then cause and fix. Read before any debugging. | One line each. |
| **Session log** ([template](templates/wrapup_template.md)) | Appended at the end of every session: numbered decisions (with the alternatives rejected), new ideas, new risks. Never edited afterwards. | Append-only; searched, never read whole. |
| **Kickoff** ([template](templates/kickoff_template.md)) | A short prompt that opens the next session: what to read, the first checks, the one goal. | Fits on one screen. |

## The session routine

1. **Read** the Core and the solved-bugs list. The AI gives a short "read receipt": what's urgent, what bears on today's goal, what still needs checking.
2. **Check** that the system is healthy (one read-only command).
3. **One goal**, broken into small steps, each confirmed before the next.
4. **Wrap up:** append the session log, update the Core with targeted edits, write the next kickoff.

## The rules that mattered most

- **An AI's summary is not verification.** Only raw output counts: a file hash, a diff, a log line, a screenshot.
- **Two lanes.** Anything that needs admin rights is a single command I paste and read myself. Everything else goes to a coding agent as one written instruction file (see the [template](templates/instruction_file_template.txt)) with hard limits, expected hashes and "stop and report if a check fails".
- **One step at a time** for anything I type: one command, where it runs, what it does, what good output looks like.
- **Never paste a secret into a chat.** Commands that touch a secret prompt for it locally.
- **A claim in a handoff is a hypothesis.** Check it on disk before it sets priorities.
- **Numbers are permanent.** Decisions, ideas, risks and rules keep their numbers forever; history is appended, never rewritten.
- **Pressure-test before agreeing.** The assistant is told to find the weakest point of an idea before it supports it.
