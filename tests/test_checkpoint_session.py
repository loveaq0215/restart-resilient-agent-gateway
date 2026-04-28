from restart_resilient_agent_gateway.checkpoint import CheckpointStore
from restart_resilient_agent_gateway.session_store import SessionStore


def test_checkpoint_roundtrip(tmp_path):
    store = CheckpointStore(tmp_path)
    store.save("demo:thread:1", todos=[{"content": "x", "status": "in_progress"}], last_action="did x")
    loaded = store.load("demo:thread:1")
    assert loaded["last_action"] == "did x"
    assert "did x" in store.build_resume_context("demo:thread:1")


def test_session_pending_lifecycle(tmp_path):
    sessions = SessionStore(tmp_path / "sessions.json")
    sessions.mark_resume_pending("demo:thread:1", reason="test")
    assert len(list(sessions.pending_sessions())) == 1
    sessions.clear_resume_pending("demo:thread:1")
    entry = sessions.load()["demo:thread:1"]
    assert entry["resume_pending"] is False
    assert entry["resume_reason"] is None
