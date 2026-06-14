# Steam Game Performance Diagnostic

Read-only analysis core for Steam game performance diagnostics.

This fresh public seed is extracted from `RJW34/SteamGameDiagnostic` without the mutating optimizer surfaces. It focuses on frame-time analysis, bottleneck classification, spike correlation, engine detection from supplied module/path evidence, and JSON report generation from synthetic or captured samples.

## Safety Boundary

- Included: offline/sample analysis, report generation, recommendation ranking, and non-mutating engine hints.
- Excluded: registry writes, Steam launch-option writes, game config rewrites, NVIDIA persistence-mode changes, process priority changes, and thread affinity changes.
- Related later repo: `windows-optimizer-absolute`, but only after dry-run, rollback, admin scope, and CI simulation are proven.

## Install

```bash
python -m pip install -e ".[dev]"
```

## Verify

```bash
python -m compileall -q steam_game_diagnostic tests
python -m pytest -q
python -m steam_game_diagnostic.cli sample-report fixtures/samples/frame_session.json --output output/sample-report.json
python -m steam_game_diagnostic.cli optimizer-contract output/sample-report.json --output output/optimizer-recommendations.json
```

## CLI

```bash
sgpd sample-report fixtures/samples/frame_session.json --output output/sample-report.json
sgpd optimizer-contract output/sample-report.json --output output/optimizer-recommendations.json
```

The CLI consumes an explicit JSON sample. It does not inspect running processes, change Windows settings, edit Steam configuration, or write to the registry.

## Agent Notes

Future agents should preserve the diagnostic-first boundary. Live Windows collectors can be added back as optional read-only plugins once they have mocked tests and clear dependency gates. Mutating optimizers belong in a separate opt-in remediation package.

`optimizer-contract` emits `sgpd-optimizer-recommendations/v1`, a ranked,
review-only handoff for future optimizer tooling. It carries
`mutation_approval=false`, applies no changes, and requires a separate
owner-approved optimizer package before any Windows, Steam, GPU, process, or game
setting can change.

## Docs

- `docs/AGENT_PROJECT_STATUS.md`
- `docs/INTEGRATION_CONTRACT.md`
- `docs/PUBLIC_RELEASE_CHECKLIST.md`
- `docs/TRUST_BOUNDARIES.md`
- `docs/WINDOWS_OPTIMIZER_FUTURE.md`
