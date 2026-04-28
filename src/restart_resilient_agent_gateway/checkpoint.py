from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _expand(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()


def _slugify(key: str) -> str:
    return key.replace(":", "_").replace("/", "_")[:120]


@dataclass
class CheckpointStore:
    """Small JSON checkpoint store for gateway session recovery."""

    home: str | Path = "~/.restart-resilient-agent-gateway"

    @property
    def checkpoint_dir(self) -> Path:
        return _expand(self.home) / "checkpoints"

    def path_for(self, session_key: str) -> Path:
        return self.checkpoint_dir / f"state_{_slugify(session_key)}.json"

    def save(
        self,
        session_key: str,
        *,
        todos: list[dict[str, Any]] | None = None,
        tmux_sessions: list[dict[str, Any]] | None = None,
        last_action: str = "",
        extra: dict[str, Any] | None = None,
    ) -> Path:
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        state = {
            "session_key": session_key,
            "timestamp": time.time(),
            "todos": todos or [],
            "tmux_sessions": tmux_sessions or [],
            "last_action": last_action,
            "extra": extra or {},
        }
        path = self.path_for(session_key)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        return path

    def load(self, session_key: str) -> dict[str, Any] | None:
        path = self.path_for(session_key)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def clear(self, session_key: str) -> bool:
        path = self.path_for(session_key)
        if path.exists():
            path.unlink()
            return True
        return False

    def build_resume_context(
        self,
        session_key: str,
        *,
        tmux_active: list[dict[str, Any]] | None = None,
    ) -> str:
        checkpoint = self.load(session_key)
        parts: list[str] = []
        if checkpoint:
            ts = checkpoint.get("timestamp")
            if ts:
                dt = datetime.fromtimestamp(float(ts), tz=timezone.utc)
                parts.append(f"Last checkpoint: {dt:%Y-%m-%d %H:%M:%S UTC}")
            if checkpoint.get("last_action"):
                parts.append(f"Last action: {checkpoint['last_action']}")
            pending = [t for t in checkpoint.get("todos", []) if t.get("status") in {"pending", "in_progress"}]
            if pending:
                lines = "\n".join(f"- [{t.get('status', '?')}] {t.get('content', '?')}" for t in pending[:10])
                parts.append("Pending tasks:\n" + lines)
        if tmux_active:
            alive = [s for s in tmux_active if s.get("alive")]
            done = [s for s in tmux_active if not s.get("alive")]
            if alive:
                lines = "\n".join(f"- {s.get('tmux_session')}: {str(s.get('command', '?'))[:100]}" for s in alive[:5])
                parts.append("Surviving tmux sessions:\n" + lines)
            if done:
                lines = "\n".join(f"- {s.get('tmux_session')}: exited" for s in done[:5])
                parts.append("Completed tmux sessions:\n" + lines)
        return "\n\n".join(parts)
