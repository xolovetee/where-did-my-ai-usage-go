#!/usr/bin/env python3
"""Which Claude Code chats used the most this week, and what kind of work it was.

  usage.py [--days 7] [--ago 0] [--top 15] [--folder ~/.claude/projects]

Reads the chat logs Claude Code keeps on this computer. It counts tokens and never prints what you said,
only each chat's name. Shares are weighted by list price (prices.csv), because one written word costs
more than one word reread. They are shares of your use, not a bill.
Plain Python 3.9+, nothing to install, nothing leaves the computer.
"""
import argparse
import csv
import datetime
import json
import sys
from collections import defaultdict
from pathlib import Path

KINDS = ("wrote", "new reading", "saved for reuse", "reread")


def load_prices(path):
    try:
        text = Path(path).expanduser().read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        sys.exit(f"STOPPED: I can't read {path}.")
    lines = [l for l in text.splitlines() if l.strip(' ,;\t"') and not l.lstrip('"').startswith("#")]
    split = ";" if lines and lines[0].count(";") > lines[0].count(",") else ","
    out = {}
    for r in csv.DictReader(lines, delimiter=split):
        try:
            out[r["model"].strip()] = {k: float(r[k]) for k in ("input", "output", "write_5m", "write_1h", "read")}
        except (KeyError, TypeError, ValueError, AttributeError):
            sys.exit(f"STOPPED: this line in {Path(path).name} needs a model name and five prices: {', '.join(str(v) for v in r.values())}")
    return out


def price_for(model, prices):
    hits = [m for m in prices if model.startswith(m)]
    return prices[max(hits, key=len)] if hits else None


def tokens(u):
    """(written, new, saved 5 min, saved 1 hour, reread)"""
    if not isinstance(u, dict):
        return 0, 0, 0, 0, 0
    num = lambda x: x if isinstance(x, (int, float)) else int(x) if isinstance(x, str) and x.isdigit() else 0
    if not any(u.get(k) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")):
        parts = [x for x in (u["iterations"] if isinstance(u.get("iterations"), list) else []) if isinstance(x, dict)]
        if parts:
            return tuple(sum(x) for x in zip(*(tokens({**p, "iterations": []}) for p in parts)))
    split = u.get("cache_creation")
    hour = num(split.get("ephemeral_1h_input_tokens")) if isinstance(split, dict) else 0
    five = max(num(u.get("cache_creation_input_tokens")) - hour, 0)
    return num(u.get("output_tokens")), num(u.get("input_tokens")), five, hour, num(u.get("cache_read_input_tokens"))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--days", type=float, default=7)
    p.add_argument("--ago", type=float, default=0, help="end this many days ago, so --days 7 --ago 7 is last week")
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--folder", default="~/.claude/projects")
    p.add_argument("--prices", default=str(Path(__file__).resolve().parent.parent / "prices.csv"))
    a = p.parse_args()
    root, prices = Path(a.folder).expanduser(), load_prices(a.prices)
    if not root.is_dir():
        sys.exit(f"STOPPED: I can't find Claude Code's chat logs in {root}.")
    if not (0 < a.days <= 3650 and 0 <= a.ago <= 3650):
        sys.exit("STOPPED: --days and --ago need a number of days, like 7.")
    until = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=a.ago)
    since = until - datetime.timedelta(days=a.days)
    names, helpers, replies, unknown, broken = {}, set(), {}, set(), 0
    for f in sorted(root.rglob("*.jsonl")):
        if not f.is_file() or f.stat().st_mtime < since.timestamp():
            continue
        helper = "subagents" in f.parts
        chat = f.parts[f.parts.index("subagents") - 1] if helper else f.stem
        with open(f, encoding="utf-8", errors="replace") as lines:
            for line in lines:
                if '"usage"' not in line and '-title"' not in line and '"summary"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    broken += 1
                    continue
                if not isinstance(d, dict):
                    continue
                kind = d.get("type")
                if kind in ("custom-title", "ai-title", "summary") and not helper:
                    rank = {"summary": 0, "ai-title": 1, "custom-title": 2}[kind]
                    title = d.get("customTitle") or d.get("aiTitle") or d.get("title") or d.get("summary")
                    if title and rank >= names.get(chat, (-1,))[0]:
                        names[chat] = (rank, " ".join(str(title).split())[:60])
                m = d.get("message")
                if kind != "assistant" or not isinstance(m, dict) or not m.get("usage") or not d.get("timestamp"):
                    continue
                try:
                    when = datetime.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
                except (ValueError, AttributeError):
                    broken += 1
                    continue
                when = when if when.tzinfo else when.replace(tzinfo=datetime.timezone.utc)
                if not since <= when <= until:
                    continue
                # one reply is logged several times, and copied into forked chats, so count each id once
                key, now = str(m.get("id") or d.get("uuid")), tokens(m["usage"])
                old = replies.get(key)
                if old is None:
                    replies[key] = [chat, helper, str(m.get("model") or "unknown"), now, d["timestamp"][:10]]
                elif sum(now) > sum(old[3]):
                    old[3] = now
    chats, models, days, kinds = defaultdict(lambda: [0.0, 0, 0.0, 0.0]), defaultdict(float), defaultdict(float), [0.0] * 4
    for chat, helper, model, (out, new, five, hour, again), day in replies.values():
        if model == "<synthetic>":
            continue
        x = price_for(model, prices)
        if not x:
            unknown.add(model)
            continue
        parts = (out * x["output"], new * x["input"], five * x["write_5m"] + hour * x["write_1h"], again * x["read"])
        c = chats[chat]
        c[0] += sum(parts)
        c[1] += 1
        c[2] += sum(parts) if helper else 0
        c[3] += parts[3]
        models[model] += sum(parts)
        days[day] += sum(parts)
        kinds = [k + v for k, v in zip(kinds, parts)]
    total = sum(models.values())
    if not total:
        sys.exit("NOT COUNTED, add these to prices.csv: " + ", ".join(sorted(unknown)) if unknown else "Nothing to count in that time.")
    same = defaultdict(list)
    for chat, row in chats.items():
        same[names.get(chat, (0, f"(no name) {chat[:8]}"))[1]].append(row)
    share = lambda v: f"{v / total * 100:5.1f}%"
    print(f"{since:%b} {since.day} to {until:%b} {until.day}, on this computer: {len(chats)} chats, {len(replies):,} replies\n\nWHICH CHATS")
    order = sorted(same.items(), key=lambda kv: -sum(r[0] for r in kv[1]))
    for name, rows in order[:a.top]:
        used, extra = sum(r[0] for r in rows), sum(r[2] for r in rows)
        again = sum(r[3] for r in rows) / used if used else 0
        note = f"  ran {len(rows)} times" if len(rows) > 1 else ""
        note += f"  ({extra / used * 100:.0f}% by helpers it started)" if extra > used * 0.05 else ""
        note += f"  ({again * 100:.0f}% was rereading)" if again > 0.5 else ""
        print(f"  {share(used)}  {name}{note}")
    if len(order) > a.top:
        print(f"  {share(sum(r[0] for _, rows in order[a.top:] for r in rows))}  everything else")
    print("\nWHAT KIND OF WORK")
    for k, v in zip(KINDS, kinds):
        print(f"  {share(v)}  {k}")
    print("\nWHICH MODEL")
    for m, v in sorted(models.items(), key=lambda x: -x[1]):
        print(f"  {share(v)}  {m}")
    print("\nWHICH DAY (UTC)")
    for d, v in sorted(days.items()):
        print(f"  {share(v)}  {d}")
    if unknown:
        print("\nNOT COUNTED, add these to prices.csv: " + ", ".join(sorted(unknown)))
    if broken:
        print(f"\n{broken} log lines couldn't be read.")


if __name__ == "__main__":
    main()
