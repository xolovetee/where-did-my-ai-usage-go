---
name: where-did-my-ai-usage-go
description: Shows which Claude Code chats and scheduled routines used the most this week, what kind of work it was, and what to change first. Use when someone hits their usage limit, asks where their usage or tokens went, or wants a weekly usage report. Reads Claude Code's own logs.
---

# Where Did My AI Usage Go?

A Claude skill by [xolovetee](https://xolovetee.com/?utm_source=github&utm_medium=readme&utm_campaign=where-did-my-ai-usage-go).

When you hit a limit, it's usually two or three chats doing most of it. This finds them.

It reads the logs Claude Code keeps on the computer. In the regular Claude app, or anywhere those logs aren't there, use `one-page-version.md`. Never run the script on an empty computer and call that the answer.

## Run it

From this skill's folder:

```
python3 scripts/usage.py --days 7
```

It reads the logs and prints the names of chats, never what was said in them.

The shares are weighted by list price, because writing costs more than rereading. **Before the first run of the month,** open the pricing page linked at the top of `prices.csv` and update any price that changed. The result is a share of their use, not a bill.

For the real number against their limit, they can type `/usage` in Claude Code in a terminal, or open the usage page in their settings.

## Read it

| What you see | What it usually means | Try this |
|---|---|---|
| Mostly **reread** | A long chat reads itself again on every message | Start a new chat for each new job. Save what matters to a file first. |
| Mostly **saved for reuse** | Long breaks inside a big chat, or big files coming in | Finish a job in one sitting. Point it to the part of the file it needs. |
| Mostly **wrote** | Long answers, or whole files rewritten for one small fix | Ask for only the part that changed |
| Mostly **new reading** | Big pages, files or screenshots | Give it less to read |
| A lot **by helpers** | It started other agents to help | Ask it to use fewer, or a smaller model for simple checks |
| A routine that **ran many times** | A schedule that's busier than it needs to be | Run it less often, or only when something changed |
| The biggest **model** doing simple jobs | | Use a smaller model for sorting, copying and checking |

These are places to look. Open the chat and make sure before you say that's the reason.

## The report

Keep it under a page:

```
# Where my usage went: December 28 to January 3

**Most of it:** three chats used 61%.

1. Newsletter helper, 28%. It's one chat from October, and 70% of its use was rereading itself.
   Try: start a new one each month.
2. ...

**Change this first:** one thing, and why
**Leave these alone:** chats that used a lot and were worth it
```

- A big number isn't a bad number. Ask if the work was worth it before you suggest a cut.
- Compare with the week before: `--days 7 --ago 7`.
- Never promise how much they'll save.

## Rules

- **Look only.** Don't delete chats or logs, change a model or edit a routine without a yes.
- If their AI can run on a schedule, offer a weekly report and wait for a yes. A weekly check is enough. Checking usage uses some too.
