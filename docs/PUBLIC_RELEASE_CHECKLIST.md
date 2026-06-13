# Public Release Checklist

- Confirm final repository name and description.
- Run `python -m compileall -q steam_game_diagnostic tests`.
- Run `python -m pytest -q`.
- Run current-tree high-confidence and gitleaks scans.
- Confirm no mutating optimizer modules are present.
- Confirm no ETL traces, captures, generated reports, binaries, credentials, or local machine paths are committed.
- Get explicit owner approval before creating/pushing a fresh GitHub repo.
