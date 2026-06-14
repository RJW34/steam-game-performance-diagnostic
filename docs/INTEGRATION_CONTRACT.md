# Integration Contract

The stable public contract is a JSON sample in and a JSON diagnostic report out,
plus a review-only ranked recommendation contract out.

Current report schema version: `sgpd-report/v1`.
Current optimizer handoff schema version: `sgpd-optimizer-recommendations/v1`.

## Input Shape

```json
{
  "target_fps": 144,
  "frame_times_ms": [6.9, 7.1, 24.0],
  "timestamps_s": [0.0, 0.0069, 0.014],
  "cpu_utilization": [55, 58, 94],
  "gpu_utilization": [92, 91, 30],
  "io_read_mb": [2, 3, 110],
  "gpu_temperature": [68, 69, 70],
  "gpu_power_percent": [70, 73, 75],
  "modules": [{"name": "UnityPlayer.dll", "path": "C:/Games/Game/UnityPlayer.dll"}],
  "system": {"cpu_name": "Example CPU", "ram_gb": 32},
  "game": {"name": "Example Game", "steam_app_id": 123}
}
```

## Output Shape

The report contains:

- `schema_version` with value `sgpd-report/v1`
- system/game snapshots when provided
- frame-time analysis
- bottleneck analysis
- spike correlation
- engine info
- ranked hypotheses
- raw collector/sample values copied under `collector_results`

The optimizer handoff contains:

- `schema_version` with value `sgpd-optimizer-recommendations/v1`
- source report schema/id
- `mutation_approval=false`
- `applies_changes=false`
- ranked recommendations copied from the report hypotheses
- review-only suggestion text, evidence, validation method, and rollback notes
- disallowed action classes for registry, service, Steam, game config, process,
  affinity, and GPU mutation

## Downstream Consumer Rules

Downstream tools may consume report JSON as evidence for suggestions, dashboards,
or dry-run plans, but they must not treat hypotheses as applied changes. The
optimizer handoff is a recommendation packet only; it is not an apply plan.

A future optimizer must live in a separate owner-approved optimizer package. It
must be dry-run by default and must include backups, rollback tests, admin
warnings, and explicit apply commands before any Windows, Steam, GPU, process, or
game setting can change.

## Disallowed Public Inputs

- no raw ETW traces, PresentMon captures, game-memory dumps, private machine
  evidence, or user-identifying paths committed to the seed
- no registry, service, startup, process-priority, CPU-affinity, GPU-state,
  Steam launch-option, or game-config mutation inputs
- no optimizer state imported from `windowsoptimizerabso` until its own public
  dry-run and rollback gates exist

No optimizer action is applied by this contract.
