# Contributing

Thank you for considering a contribution. This project is intentionally small and conservative. Contributions are welcome when they make restart recovery easier to understand, test, or adapt.

## Project principles

- Prefer explicit durable state over hidden heuristics.
- Keep recovery behavior observable and testable.
- Avoid claiming exact continuation of an interrupted LLM stream.
- Do not add external services or heavy dependencies unless there is a clear reason.
- Keep examples generic. Do not include private chat IDs, tokens, or production logs.

## Local setup

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e . pytest
pytest -q
python -m restart_resilient_agent_gateway.harness --mode dry --home ./.rr-demo
```

`tmux` is required for the long-task survival part of the harness.

## Pull requests

A good PR includes:

- a short explanation of the failure mode or use case,
- focused code changes,
- tests or a reproducible manual test,
- documentation updates when behavior changes.

## Security and privacy

Never include real bot tokens, GitHub PATs, private thread IDs, customer logs, or credentials. If a bug requires logs, redact sensitive values before sharing.
