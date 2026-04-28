# FAQ

## Does this resume the same LLM request?

No. If the process dies while an LLM response is streaming, that stream is gone. This project focuses on task-level recovery: reading durable state and continuing safely in a new turn.

## Why use `tmux`?

It is a simple way to keep shell work outside the gateway process. If your deployment already uses `systemd-run --user`, Kubernetes Jobs, Celery, or another durable worker system, you can adapt the same checkpoint and recovery ideas to that instead.

## Can I clear `resume_pending` before delivery?

Usually no. Clear it after successful delivery so failures can be retried. Some systems may pre-clear to avoid retry loops, but that policy should be explicit and separately logged.

## Why not resume recently active sessions automatically?

Clean restarts happen often. Resuming every recently active session can create confusing duplicate messages. Explicit pending markers are safer.

## Is this tied to Discord?

No. The original problem came from a Discord gateway, but the primitives are platform-neutral.
