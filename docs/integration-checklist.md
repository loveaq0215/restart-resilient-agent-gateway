# Integration checklist

Use this checklist when adapting the project to a real gateway.

## Gateway state

- [ ] Every chat/thread session has a stable session key.
- [ ] The session record stores enough destination metadata to send a recovery message.
- [ ] The gateway and startup hook use the same session-store abstraction.
- [ ] `resume_pending` is marked only for sessions that really need recovery.
- [ ] Stale pending sessions have an explicit cleanup policy.

## Checkpoints

- [ ] The agent writes a checkpoint after meaningful progress.
- [ ] The checkpoint includes current todos or next steps.
- [ ] The checkpoint includes durable output paths when useful.
- [ ] The checkpoint does not include secrets or raw private transcripts.

## Long tasks

- [ ] Long shell commands run outside the gateway process tree.
- [ ] The recovery hook can inspect whether the long task is still running or finished.
- [ ] Finished task output remains available after restart.

## Idempotency

- [ ] External side effects have markers, request IDs, or verification checks.
- [ ] Recovery code does not blindly repeat unsafe operations.
- [ ] Duplicate side-effect prevention is tested.

## Live restart test

- [ ] Mark a non-critical test session as pending.
- [ ] Restart the gateway.
- [ ] Confirm recovery output appears in the original destination.
- [ ] Confirm `resume_pending=false` and `resume_reason=null` after delivery.
- [ ] Confirm logs used for evidence are scoped to the current test.
