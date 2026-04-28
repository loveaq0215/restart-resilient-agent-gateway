"""Minimal gateway integration sketch.

This file is intentionally not a full bot. It shows the state transitions a real
Discord/Telegram/Slack gateway should implement.
"""

from restart_resilient_agent_gateway import CheckpointStore, SessionStore

HOME = "./.rr-example"
SESSION_KEY = "discord:thread:example-thread-id"

sessions = SessionStore(f"{HOME}/sessions.json")
checkpoints = CheckpointStore(HOME)

# During normal work:
sessions.ensure(SESSION_KEY, destination="discord-thread:example-thread-id")
checkpoints.save(
    SESSION_KEY,
    todos=[{"id": "step-1", "content": "run long task", "status": "in_progress"}],
    last_action="Started long task and wrote durable output path",
)

# Before restart, or after crash detection:
sessions.mark_resume_pending(SESSION_KEY, reason="gateway_restart")

# On next startup:
for key, entry in sessions.pending_sessions():
    context = checkpoints.build_resume_context(key)
    print(f"Would resume {key} with context:\n{context}")
    # deliver_to_original_destination(entry["destination"], recovery_message)
    sessions.clear_resume_pending(key)
