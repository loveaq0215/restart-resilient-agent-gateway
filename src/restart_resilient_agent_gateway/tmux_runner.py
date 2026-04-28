from __future__ import annotations

import json
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def _run_tmux(*args: str) -> subprocess.CompletedProcess[str]:
    if not shutil.which("tmux"):
        raise RuntimeError("tmux is required but was not found in PATH")
    return subprocess.run(["tmux", *args], capture_output=True, text=True, timeout=30)


def _safe_name(name: str) -> str:
    return name.replace(".", "_").replace(":", "_").replace("/", "_")[:120]


@dataclass
class TmuxRunner:
    """Detached tmux runner for long tasks that should survive gateway restarts."""

    home: str | Path = "~/.restart-resilient-agent-gateway"

    @property
    def registry_path(self) -> Path:
        return Path(self.home).expanduser().resolve() / "tmux_sessions.json"

    def _load_registry(self) -> dict[str, Any]:
        if not self.registry_path.exists():
            return {"sessions": {}}
        try:
            return json.loads(self.registry_path.read_text(encoding="utf-8"))
        except Exception:
            return {"sessions": {}}

    def _save_registry(self, data: dict[str, Any]) -> None:
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.registry_path.with_suffix(self.registry_path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.registry_path)

    def run(self, command: str, *, name: str | None = None, session_key: str = "", workdir: str | None = None, extra: dict[str, Any] | None = None) -> str:
        name = _safe_name(name or f"rrag_{session_key or 'anon'}_{int(time.time())}")
        shell_cmd = command if not workdir else f"cd {shlex_quote(workdir)} && {command}"
        result = _run_tmux("new-session", "-d", "-s", name, "bash", "-lc", shell_cmd)
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or "tmux new-session failed")
        _run_tmux("set-option", "-t", name, "remain-on-exit", "on")
        registry = self._load_registry()
        registry["sessions"][name] = {
            "tmux_session": name,
            "session_key": session_key,
            "command": command,
            "workdir": workdir,
            "started_at": time.time(),
            "status": "running",
            **(extra or {}),
        }
        self._save_registry(registry)
        return name

    def read(self, name: str) -> dict[str, Any]:
        live = self._live_names()
        if name not in live:
            return {"output": "", "status": "exited", "exit_code": None}
        output = _run_tmux("capture-pane", "-t", name, "-p", "-S", "-", "-E", "-").stdout
        dead = _run_tmux("display-message", "-t", name, "-p", "#{pane_dead_status}").stdout.strip()
        return {"output": output, "status": "exited" if dead else "running", "exit_code": int(dead) if dead else None}

    def list(self, session_key: str = "") -> list[dict[str, Any]]:
        registry = self._load_registry()
        live = self._live_names()
        out = []
        changed = False
        for name, info in registry.get("sessions", {}).items():
            if session_key and info.get("session_key") != session_key:
                continue
            item = dict(info)
            item["alive"] = name in live
            if not item["alive"] and item.get("status") == "running":
                item["status"] = "exited"
                registry["sessions"][name] = item
                changed = True
            out.append(item)
        if changed:
            self._save_registry(registry)
        return out

    def kill(self, name: str) -> bool:
        _run_tmux("kill-session", "-t", name)
        registry = self._load_registry()
        existed = name in registry.get("sessions", {})
        registry.get("sessions", {}).pop(name, None)
        self._save_registry(registry)
        return existed

    def _live_names(self) -> set[str]:
        result = _run_tmux("list-sessions", "-F", "#{session_name}")
        if result.returncode != 0:
            return set()
        return set(filter(None, result.stdout.splitlines()))


def shlex_quote(value: str) -> str:
    import shlex
    return shlex.quote(value)
