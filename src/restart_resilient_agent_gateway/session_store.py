from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class SessionStore:
    """Minimal atomic JSON session store used by the examples and tests.

    Real gateways often maintain an in-memory session cache. In that case, expose
    mark/clear methods on that cache and use them from both gateway and hook code.
    Avoid direct file edits from a hook while the gateway cache can overwrite them.
    """

    path: str | Path

    def _path(self) -> Path:
        return Path(self.path).expanduser().resolve()

    def load(self) -> dict[str, dict[str, Any]]:
        path = self._path()
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def save(self, data: dict[str, dict[str, Any]]) -> None:
        path = self._path()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    def ensure(self, session_key: str, **fields: Any) -> dict[str, Any]:
        data = self.load()
        entry = data.setdefault(session_key, {})
        entry.update(fields)
        entry.setdefault("created_at", _now())
        entry["updated_at"] = _now()
        self.save(data)
        return entry

    def mark_resume_pending(self, session_key: str, *, reason: str) -> None:
        data = self.load()
        entry = data.setdefault(session_key, {})
        entry["resume_pending"] = True
        entry["resume_reason"] = reason
        entry["last_resume_marked_at"] = _now()
        entry["updated_at"] = _now()
        self.save(data)

    def clear_resume_pending(self, session_key: str) -> None:
        data = self.load()
        entry = data.setdefault(session_key, {})
        entry["resume_pending"] = False
        entry["resume_reason"] = None
        entry["last_resume_marked_at"] = None
        entry["updated_at"] = _now()
        self.save(data)

    def pending_sessions(self) -> Iterable[tuple[str, dict[str, Any]]]:
        for key, entry in self.load().items():
            if entry.get("resume_pending") is True:
                yield key, entry
