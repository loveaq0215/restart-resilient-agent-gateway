# Security Policy

## Supported versions

This project is currently pre-1.0. Security fixes are applied to the `main` branch.

## Reporting a vulnerability

Please do not open a public issue containing secrets or exploit details. Instead, contact the repository owner privately through GitHub if possible, or open a minimal public issue that says a private security report is needed without including sensitive details.

## Sensitive data guidance

This project deals with gateway state and chat destinations. Before sharing examples or logs, redact:

- bot tokens and API keys,
- GitHub PATs,
- private chat/thread/channel IDs,
- user IDs and private server names,
- internal URLs and file paths if they reveal sensitive information.

The code in this repository should treat logs as potentially sensitive operational data.
