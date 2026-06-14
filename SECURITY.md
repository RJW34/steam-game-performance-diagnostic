# Security Policy

This repository is a public-safe diagnostic seed. It must stay read-only by default.

Do not commit credentials, local `.env` files, API keys, private keys, session cookies, tokens, generated runtime state, personal data, raw ETW traces, Steam account identifiers, local machine paths, or proprietary benchmark captures.

If a secret or private capture is committed:

1. Revoke or rotate the affected credential or remove the private source at the provider first.
2. Remove it from the current tree.
3. If this repository may become public, rewrite history or publish from a fresh cleaned repository.
4. Re-run `gitleaks detect --source . --redact=100 --no-banner` before changing visibility.

Use `.env.example` for required configuration names with placeholder values only. This seed currently does not require live credentials.

Windows collection and optimizer work must remain outside this public seed unless it is optional, read-only, mocked in tests, and documented as non-mutating. Registry writes, Steam launch-option writes, game config rewrites, GPU setting mutation, process priority changes, and thread affinity changes belong in a separate owner-approved remediation package.
