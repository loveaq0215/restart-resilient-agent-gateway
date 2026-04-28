from __future__ import annotations

import argparse
import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

from .checkpoint import CheckpointStore
from .session_store import SessionStore
from .tmux_runner import TmuxRunner


def run_dry(home: str | Path, *, session_key: str = "demo:thread:local") -> dict:
    home = Path(home).expanduser().resolve()
    test_id = "dry_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_dir = home / "restart_resilience_tests" / test_id
    out_dir.mkdir(parents=True, exist_ok=True)
    marker = out_dir / "idempotency.marker"
    counter = out_dir / "side_effect_count.txt"
    tmux_output = out_dir / "long_task_output.txt"

    def idempotent_side_effect() -> str:
        if marker.exists():
            return "skipped_existing_marker"
        marker.write_text(datetime.now(timezone.utc).isoformat() + "\n", encoding="utf-8")
        counter.write_text("1\n", encoding="utf-8")
        return "created_marker"

    first = idempotent_side_effect()
    second = idempotent_side_effect()

    checkpoints = CheckpointStore(home)
    sessions = SessionStore(home / "sessions.json")
    tmux = TmuxRunner(home)
    sessions.ensure(session_key, destination="local-demo")
    checkpoints.save(
        session_key,
        todos=[{"id": "long-task", "content": "wait for tmux job", "status": "in_progress"}],
        last_action="Created idempotency marker and started dry-run recovery test",
        extra={"test_id": test_id, "output_dir": str(out_dir)},
    )

    tmux_name = None
    tmux_done = False
    if shutil.which("tmux"):
        cmd = f"for i in 1 2 3; do echo tick-$i >> {tmux_output}; sleep 1; done; echo LIVE_TASK_DONE >> {tmux_output}"
        tmux_name = tmux.run(cmd, name=f"rrag_{test_id}", session_key=session_key, workdir=str(out_dir))
        deadline = time.time() + 10
        while time.time() < deadline:
            text = tmux_output.read_text(errors="ignore") if tmux_output.exists() else ""
            if "LIVE_TASK_DONE" in text:
                tmux_done = True
                break
            time.sleep(0.5)
        tmux.kill(tmux_name)
    else:
        tmux_done = False

    sessions.mark_resume_pending(session_key, reason="dry_run_restart_simulation")
    pending_before = list(sessions.pending_sessions())
    resume_context = checkpoints.build_resume_context(session_key, tmux_active=tmux.list(session_key))
    # Simulate successful deterministic delivery in dry-run mode.
    sessions.clear_resume_pending(session_key)
    final_entry = sessions.load().get(session_key, {})

    checks = {
        "checkpoint_saved": checkpoints.path_for(session_key).exists(),
        "resume_context_readable": "Last action" in resume_context,
        "idempotency_marker_not_duplicated": first == "created_marker" and second == "skipped_existing_marker" and counter.read_text().strip() == "1",
        "tmux_long_task_completed": tmux_done,
        "resume_pending_marked_then_cleared": bool(pending_before) and final_entry.get("resume_pending") is False and final_entry.get("resume_reason") is None,
    }
    result = {"test_id": test_id, "home": str(home), "output_dir": str(out_dir), "tmux_session": tmux_name, "checks": checks, "passed": all(checks.values())}
    (out_dir / "report.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Restart-resilience dry-run harness")
    parser.add_argument("--mode", choices=["dry"], default="dry")
    parser.add_argument("--home", default="~/.restart-resilient-agent-gateway")
    parser.add_argument("--session-key", default="demo:thread:local")
    args = parser.parse_args()
    result = run_dry(args.home, session_key=args.session_key)
    print(f"TL;DR: restart-resilience dry-run {'passed' if result['passed'] else 'failed'}")
    print("Checks: " + "; ".join(f"{k}={'pass' if v else 'fail'}" for k, v in result["checks"].items()))
    print(f"Report: {result['output_dir']}/report.json")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
