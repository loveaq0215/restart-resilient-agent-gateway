"""Skeleton for an auto-resume startup hook.

Adapt this to your gateway's delivery and agent APIs. The key policy choices are:
- only resume explicit pending sessions;
- build recovery context from durable state;
- clear pending only after successful delivery, or document any pre-clear policy;
- use the same SessionStore/cache that the gateway uses.
"""

from restart_resilient_agent_gateway import CheckpointStore, SessionStore, TmuxRunner


def handle_gateway_startup(home: str, deliver):
    sessions = SessionStore(f"{home}/sessions.json")
    checkpoints = CheckpointStore(home)
    tmux = TmuxRunner(home)

    for session_key, entry in sessions.pending_sessions():
        tmux_state = tmux.list(session_key)
        context = checkpoints.build_resume_context(session_key, tmux_active=tmux_state)
        message = (
            "Recovery after gateway restart.\n\n"
            + (context or "No checkpoint context was available.")
        )
        ok = deliver(entry, message)
        if ok:
            sessions.clear_resume_pending(session_key)
