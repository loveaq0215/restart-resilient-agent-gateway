# Restart-Resilient Agent Gateway

[![CI](https://github.com/loveaq0215/restart-resilient-agent-gateway/actions/workflows/ci.yml/badge.svg)](https://github.com/loveaq0215/restart-resilient-agent-gateway/actions/workflows/ci.yml)

Practical recovery primitives for long-running chat-based AI agents.

When an agent gateway restarts during a task, this project helps the next gateway process:

- return to the same chat or thread,
- reload checkpointed task state,
- inspect surviving `tmux` background jobs,
- avoid duplicate side effects with idempotency markers,
- and emit a concise recovery report.

It does **not** resume an interrupted LLM token stream. It provides task-level recovery building blocks that make gateway restarts survivable.

## Status

This is a small reference implementation extracted from a real Discord agent reliability test. It is intentionally conservative: the code favors explicit state, observable side effects, and simple local files over hidden magic.

## Problem this addresses

Chat-based agents often run behind a gateway process: Discord, Telegram, Slack, Matrix, Mattermost, or an internal webhook server. If that process restarts while the agent is working, several things can go wrong:

- the agent forgets which thread to reply to,
- a long shell command dies with the gateway process,
- a partially completed task is retried and duplicates a side effect,
- the restart hook sends a generic message but does not actually inspect durable state,
- the recovery path claims success even though delivery or `resume_pending` cleanup failed.

This project demonstrates a modest pattern for avoiding those failures.

## Core idea

Use explicit recovery state:

1. **Checkpoint** the current task after meaningful progress.
2. **Run long shell work outside the gateway process**, for example in detached `tmux` sessions.
3. **Mark interrupted sessions as `resume_pending`** before shutdown or after crash detection.
4. **On startup, process only explicit pending sessions.** Do not auto-resume random recently active sessions.
5. **Use idempotency markers** around side effects that must not be repeated blindly.
6. **Verify recovery with a harness** that checks delivery evidence, final pending state, checkpoints, idempotency, and long-task completion.

## What is included

```text
src/restart_resilient_agent_gateway/
  checkpoint.py       # JSON checkpoint save/load/build resume summary
  tmux_runner.py      # detached tmux runner + registry
  metrics.py          # parse auto-resume logs for delivery/clear evidence
  harness.py          # dry-run restart-resilience harness
  session_store.py    # minimal JSON session store with atomic pending updates
examples/
  auto_resume_handler_skeleton.py
  minimal_gateway_flow.py
docs/
  architecture.md
  testing.md
  integration-checklist.md
  faq.md
scripts/
  rr-harness
  rr-metrics
```

## For new users

Start with these files:

1. [Architecture](docs/architecture.md) — explains the state model and recovery flow.
2. [Testing](docs/testing.md) — describes what a meaningful restart-resilience test should verify.
3. [Integration checklist](docs/integration-checklist.md) — a practical checklist for adapting the pattern to a real gateway.
4. [FAQ](docs/faq.md) — clarifies limitations and common policy choices.

## Quick start

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .

# tmux is required for long-task survival checks
python -m restart_resilient_agent_gateway.harness --mode dry --home ./.rr-demo
```

Expected output is a short pass/fail summary plus a JSON report path.

## Integration sketch

A gateway needs three integration points:

### 1. Save checkpoints during normal work

```python
from restart_resilient_agent_gateway.checkpoint import CheckpointStore

checkpoints = CheckpointStore(home="~/.my-agent")
checkpoints.save(
    session_key="discord:thread:123",
    todos=[{"id": "build", "content": "run build", "status": "in_progress"}],
    last_action="Started package build in tmux",
    extra={"thread_id": "123"},
)
```

### 2. Mark interrupted sessions

```python
from restart_resilient_agent_gateway.session_store import SessionStore

sessions = SessionStore("~/.my-agent/sessions.json")
sessions.mark_resume_pending(
    "discord:thread:123",
    reason="gateway_shutdown_during_active_turn",
)
```

### 3. Resume only explicit pending sessions on startup

```python
for key, entry in sessions.pending_sessions():
    context = checkpoints.build_resume_context(key, tmux_active=[])
    # Give `context` to your agent or deterministic recovery reporter.
    # After a successful delivery to the original chat/thread:
    sessions.clear_resume_pending(key)
```

The important part is the order: inspect durable state, deliver a recovery result to the original destination, then clear the pending flag using the same session store that the gateway uses.

## Safety and limitations

This project intentionally does not promise exact continuation of every task.

Supported:

- session-level recovery after gateway restart,
- checkpoint-based task summaries,
- inspection of surviving `tmux` jobs,
- idempotency-marker patterns,
- measurable delivery and pending-flag cleanup.

Not supported:

- resuming the same LLM API stream mid-token,
- reconstructing state that only existed in Python memory,
- exactly-once guarantees for arbitrary external APIs,
- deciding whether an unsafe side effect should be retried without an observable checkpoint.

## Operational guidance

- Keep recovery turns short and deterministic when possible.
- Prefer explicit `resume_pending=True` over “recently active” heuristics.
- Do not clear `resume_pending` until recovery output was delivered, unless you intentionally pre-clear to avoid retry loops and record that policy clearly.
- Use one session-store abstraction for both gateway and hook code. Direct file edits plus in-memory gateway caches can race.
- Treat logs as evidence, not truth. The final session-store state should be checked too.

## Repository goals

This is not intended to be a universal framework. The goal is to provide a clear, small, auditable pattern that other agent maintainers can copy or adapt.

## Contributing

Contributions are welcome when they improve clarity, safety, portability, or testability. See [CONTRIBUTING.md](CONTRIBUTING.md).

Please do not include real tokens, private thread IDs, production chat logs, or credentials in issues or pull requests.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## License

MIT. See [LICENSE](LICENSE).
