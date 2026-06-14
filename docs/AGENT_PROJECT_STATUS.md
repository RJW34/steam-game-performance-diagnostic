# Agent Project Status

## Purpose

This seed is a public-safe, read-only analysis core for Steam game performance
diagnostics. It consumes explicit JSON samples, analyzes frame-time and resource
signals, ranks likely bottlenecks, detects engine hints from supplied module
metadata, and writes JSON diagnostic reports.

## Current Capabilities

- Analyze frame-time consistency, stutter, and percentile timing from supplied
  samples.
- Classify likely CPU, GPU, memory, VRAM, thermal, and I/O bottlenecks from
  provided metrics.
- Correlate frame spikes with supplied utilization and I/O signals.
- Detect engine hints from provided module/path evidence.
- Generate ranked, read-only hypotheses and JSON reports through the CLI.
- Run pytest coverage for frame-time analysis, bottleneck classification,
  engine/thread hypotheses, CLI report generation, and public-safety boundaries.

## Public-Safe Exclusions

- No Windows registry, service, startup, process-priority, CPU-affinity, GPU
  state, Steam launch-option, or game-config mutations.
- No live collectors, process inspection, ETW/PresentMon capture, raw traces, or
  local machine evidence committed to the seed.
- No optimizer apply path; future remediation belongs in a separate dry-run
  first package with backups, rollback tests, admin warnings, and owner review.

## Verification Commands

Run from this seed directory:

```powershell
py -3 -m compileall -q steam_game_diagnostic tests
$env:PYTHONPATH='.'; py -3 -m pytest -q
$env:PYTHONPATH='.'; py -3 -m steam_game_diagnostic.cli sample-report fixtures/samples/frame_session.json --output output/sample-report.json
git diff --check
```

Remove `output/sample-report.json` after CLI smoke checks; generated reports are
local artifacts and should not be committed.

## Next Useful Work

- Add more synthetic sample fixtures that document distinct bottleneck classes.
- Add optional read-only collector interfaces only after mocked tests and clear
  dependency gates exist.
- Keep optimizer integration limited to the JSON report contract in
  `docs/INTEGRATION_CONTRACT.md`.
- Preserve `schema_version=sgpd-report/v1` in generated reports until a tested
  migration path exists for downstream consumers.
