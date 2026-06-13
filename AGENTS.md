# AGENTS.md

## Project Snapshot

- Repository: `steam-game-performance-diagnostic`
- Purpose: Public-safe read-only analysis core for Steam game performance diagnostics.
- Primary stack: Python
- Source lineage: fresh extraction from `RJW34/SteamGameDiagnostic`.
- Publication gate: local seed only; no GitHub repo has been created or pushed.

## Operating Rules For Agents

- Do not add registry writes, service changes, process priority changes, thread affinity changes, Steam launch-option writes, config rewrites, or NVIDIA setting mutation to this repo.
- Keep live Windows collectors optional and read-only when introduced.
- Use synthetic fixtures or mocked telemetry in tests.
- Do not commit ETL traces, raw captures, generated reports, local machine paths, credentials, or binaries.
- Run `python -m compileall -q steam_game_diagnostic tests` and `python -m pytest -q` after changes.
