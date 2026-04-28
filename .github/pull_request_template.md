## Summary

- 

## Why this change is safe

- 

## Test plan

- [ ] `python -m compileall -q src tests examples`
- [ ] `pytest -q`
- [ ] `python -m restart_resilient_agent_gateway.harness --mode dry --home ./.rr-demo`

## Notes

Please do not include secrets, private chat/thread IDs, bot tokens, or local-only paths in examples or test data.
