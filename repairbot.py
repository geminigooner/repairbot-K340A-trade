#!/usr/bin/env python3
"""repairbot-K340A-trade — bf repair man cron job.

Free, ethical improver bot: once a day it reads logs you point it at,
figures out what went wrong, classifies the failure, asks the questions
a good repair person would ask, and suggests fixes. No keys, no paywall,
no phoning home. It never changes anything by itself — it ponders,
inquires, and hands you a report. You decide.

Named after a computer that was cool.
"""
from __future__ import annotations
import argparse, json, re, sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

# --- failure taxonomy: pattern -> (kind, questions, fix suggestions) ---
RULES = [
    (r"rate.?limit|429|too many requests", "rate_limit",
     ["Which provider throttled you, and at what rate were you calling?",
      "Is there a retry/backoff, or does it hammer straight back in?"],
     ["Add exponential backoff with jitter; honour Retry-After.",
      "Cache or batch calls so the daily job asks less often."]),
    (r"403|forbidden|permission denied|not accessible by integration|unauthorized|401", "auth",
     ["Did the token/app lose access to this repo or resource?",
      "Was anything re-scoped, renamed, or moved since yesterday?"],
     ["Re-select the repo/resource in the app installation settings.",
      "Check the credential is the one you think it is — names, not values."]),
    (r"timeout|timed out|deadline exceeded|connection reset|econnreset", "timeout",
     ["Was the other side slow, or did we ask for too much at once?",
      "Does it fail at the same step every time?"],
     ["Split the job into smaller chunks with checkpoints.",
      "Raise the timeout only after checking the step is not hung."]),
    (r"out of memory|oom|killed.*memory|memoryerror", "memory",
     ["What grew since the last good run — data, batch size, context?",
      "Is something accumulating in a list that never drains?"],
     ["Stream instead of loading everything; cap batch/context size.",
      "Log peak memory so tomorrow's report can compare."]),
    (r"no space left|disk full|enospc", "disk",
     ["What filled it — logs, caches, checkpoints, downloads?",
      "Is there a cleanup step, and did it run?"],
     ["Rotate/prune logs and caches; keep only the last N artifacts."]),
    (r"traceback|exception|error:|failed|failure|exit code [1-9]", "crash",
     ["What was the last thing that changed before this started?",
      "Can you reproduce it with the smallest input?"],
     ["Read the first error, not the last — cascades lie.",
      "Pin the failing input as a regression test."]),
    (r"404|not found|no such file", "missing",
     ["Did the file/endpoint move, get renamed, or never deploy?",
      "Is the path case- and spelling-exact?"],
     ["Verify the thing exists at the exact URL/path before debugging code."]),
    (r"json|parse|syntax|invalid.*format|decode", "parse",
     ["Did the upstream format change shape?",
      "Can you save one raw sample of the bad input?"],
     ["Validate at the boundary; log a truncated raw sample on failure."]),
    (r"flaky|intermittent|sometimes|random.*fail", "flaky",
     ["Does it pass on retry with no changes?",
      "Is there shared state, timing, or ordering involved?"],
     ["Quarantine with a retry budget; record seed/timing on failure."]),
]

@dataclass
class Finding:
    kind: str
    evidence: str
    count: int = 1
    questions: list = field(default_factory=list)
    fixes: list = field(default_factory=list)

def classify(lines):
    findings = {}
    for line in lines:
        low = line.lower()
        for pattern, kind, questions, fixes in RULES:
            if re.search(pattern, low):
                if kind in findings:
                    findings[kind].count += 1
                else:
                    findings[kind] = Finding(kind, line.strip()[:240], 1, list(questions), list(fixes))
                break
    return sorted(findings.values(), key=lambda f: -f.count)

def scan(paths):
    lines = []
    for p in paths:
        path = Path(p)
        if path.is_dir():
            for f in sorted(path.rglob("*.log")) + sorted(path.rglob("*.txt")):
                lines += f.read_text(errors="replace").splitlines()
        elif path.exists():
            lines += path.read_text(errors="replace").splitlines()
        else:
            lines.append(f"error: log path not found: {p}")
    return lines

def report(findings, title="repairbot daily report"):
    if not findings:
        return f"# {title}\n\nAll quiet. Nothing broke that I can see. bf repair man approves.\n"
    out = [f"# {title}", "", f"{len(findings)} kind(s) of trouble found. I pondered. I inquire:", ""]
    for f in findings:
        out += [f"## {f.kind} (x{f.count})", f"> {f.evidence}", "", "Questions for you:"]
        out += [f"- {q}" for q in f.questions]
        out += ["", "Things to try:"]
        out += [f"- {x}" for x in f.fixes]
        out += [""]
    out.append("I changed nothing. You pick the fix; I will check again tomorrow.")
    return "\n".join(out) + "\n"

def main(argv=None):
    ap = argparse.ArgumentParser(description="bf repair man: daily log scan, classify, ask, suggest")
    ap.add_argument("logs", nargs="*", help="log files or directories (default: stdin)")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of markdown")
    ap.add_argument("--out", help="write report to this file too")
    args = ap.parse_args(argv)
    lines = scan(args.logs) if args.logs else sys.stdin.read().splitlines()
    findings = classify(lines)
    text = json.dumps([asdict(f) for f in findings], indent=2) if args.json else report(findings)
    print(text)
    if args.out:
        Path(args.out).write_text(text)
    return 1 if findings else 0

if __name__ == "__main__":
    raise SystemExit(main())
