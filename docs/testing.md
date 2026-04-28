# Testing restart resilience

A useful test should check more than “the hook ran”. Minimum checks:

1. startup hook detected exactly the intended pending session;
2. recovery output was delivered to the original chat/thread;
3. final session state has `resume_pending=false` and `resume_reason=null`;
4. checkpoint can be loaded;
5. idempotency marker prevents duplicate side effects;
6. surviving background task can be inspected after restart;
7. logs are time-scoped to the current test, not stale evidence from a previous run.

Run the bundled dry-run harness:

```bash
rr-harness --mode dry --home ./.rr-demo
```

Dry-run mode simulates delivery. A production gateway should also run a live restart test in a non-critical chat/thread.

## Interpreting results

Passing dry-run means the primitives work locally. Passing live restart means your gateway integration can actually restart and deliver the recovery output. Keep those two claims separate.
