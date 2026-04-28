# Architecture

The pattern has four small layers.

## 1. Session state

The gateway stores one record per chat/thread session. A session that needs startup recovery is marked explicitly:

```json
{
  "resume_pending": true,
  "resume_reason": "gateway_restart",
  "last_resume_marked_at": "2026-04-28T00:00:00Z"
}
```

A startup hook should scan explicit pending records only. Heuristics such as “recently active” are useful for diagnostics but risky as automatic recovery triggers.

## 2. Task checkpoint

A checkpoint is a small JSON file keyed by session. It should include enough information for a new agent turn or deterministic recovery reporter to understand what happened last:

- current todo state,
- last action summary,
- paths to durable output,
- active background task identifiers,
- destination metadata if needed.

## 3. Surviving background work

Long shell commands should not be children of the gateway process if gateway restarts kill the whole cgroup. Detached `tmux` sessions are a simple portable option. `systemd-run --user` transient units are another option on Linux.

## 4. Recovery hook

On gateway startup:

1. wait until the chat adapter can send messages,
2. load pending sessions,
3. load checkpoint and background-task status,
4. produce a short recovery response,
5. deliver it to the original destination,
6. clear `resume_pending` using the gateway's session store.

## Common race

If the hook edits `sessions.json` directly while the gateway has a separate in-memory cache, the gateway may later save stale cached data and reintroduce `resume_pending=true`. Avoid this by using one session-store abstraction from both gateway and hook code.
