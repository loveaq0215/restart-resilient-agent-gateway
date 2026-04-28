from __future__ import annotations

import argparse
import json
import re
import statistics
from datetime import datetime
from pathlib import Path
from typing import Any

TS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),(\d{3})")
THREAD_RE = re.compile(r"(?:thread[:= ]|thread/|chat[:= ])([A-Za-z0-9_-]+)")
DELIVERED_RE = re.compile(r"delivered response to thread ([A-Za-z0-9_-]+)", re.I)
SESSION_KEY_THREAD_RE = re.compile(r"thread:([^:\s]+):([^:\s]+)")


def parse_ts(line: str) -> datetime | None:
    m = TS_RE.match(line)
    if not m:
        return None
    return datetime.strptime(m.group(1) + "." + m.group(2), "%Y-%m-%d %H:%M:%S.%f")


def parse_auto_resume_log(path: str | Path, *, since: str | None = None) -> dict[str, Any]:
    log_path = Path(path).expanduser()
    start = datetime.fromisoformat(since.replace("Z", "+00:00")).replace(tzinfo=None) if since else None
    resume: list[dict[str, Any]] = []
    deliveries: list[tuple[datetime, str]] = []
    clears: list[tuple[datetime, str | None]] = []
    failures: list[str] = []
    no_output: list[str] = []
    triggers = 0
    if not log_path.exists():
        return {"error": f"log not found: {log_path}"}
    for line in log_path.read_text(errors="ignore").splitlines():
        if "auto-resume" not in line.lower():
            continue
        ts = parse_ts(line)
        if start and ts and ts < start:
            continue
        low = line.lower()
        if "hook triggered" in low:
            triggers += 1
        if "resuming session" in low:
            tm = SESSION_KEY_THREAD_RE.search(line)
            resume.append({"thread": tm.group(1) if tm else None, "resuming_ts": ts.isoformat() if ts else None})
        dm = DELIVERED_RE.search(line)
        if dm and ts:
            deliveries.append((ts, dm.group(1)))
        if "cleared resume_pending flag" in low and ts:
            tm = SESSION_KEY_THREAD_RE.search(line)
            clears.append((ts, tm.group(1) if tm else None))
        if "agent run failed" in low or "exception" in low:
            failures.append(line)
        if "agent produced no output" in low:
            no_output.append(line)
    for r in resume:
        r_ts = datetime.fromisoformat(r["resuming_ts"]) if r.get("resuming_ts") else None
        if not r_ts:
            continue
        d = [ts for ts, th in deliveries if th == r.get("thread") and ts >= r_ts]
        c = [ts for ts, th in clears if th == r.get("thread") and ts >= r_ts]
        if d:
            r["delivered_ts"] = min(d).isoformat()
        if c:
            r["cleared_ts"] = min(c).isoformat()
    completed = [r for r in resume if r.get("delivered_ts") and r.get("cleared_ts")]
    lat = []
    for r in completed:
        lat.append((datetime.fromisoformat(r["delivered_ts"]) - datetime.fromisoformat(r["resuming_ts"])).total_seconds())
    latency = {}
    if lat:
        latency = {"n": len(lat), "min": min(lat), "median": statistics.median(lat), "max": max(lat), "mean": sum(lat) / len(lat)}
    return {
        "hook_triggers": triggers,
        "resume_attempts": len(resume),
        "success_delivered_and_cleared": len(completed),
        "success_rate": (len(completed) / len(resume)) if resume else None,
        "failures": len(failures),
        "no_output_warnings": len(no_output),
        "latency_seconds": latency,
        "recent_attempts": resume[-10:],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("log", help="agent/gateway log file")
    parser.add_argument("--since")
    args = parser.parse_args()
    print(json.dumps(parse_auto_resume_log(args.log, since=args.since), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
