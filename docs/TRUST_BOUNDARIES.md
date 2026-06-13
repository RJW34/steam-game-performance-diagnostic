# Trust Boundaries

## In Scope

- Offline JSON telemetry supplied by a user or test fixture.
- Pure Python analysis functions.
- JSON reports written to an explicit output path.

## Out Of Scope

- Applying optimizer recommendations.
- Modifying Windows registry, services, startup entries, process priority, CPU affinity, GPU state, Steam launch options, or game configuration files.
- Inspecting proprietary game memory or bypassing anti-cheat systems.
- Shipping raw ETW traces, PresentMon captures, or local machine-specific evidence.

## Integration Rule

The diagnostic output can feed a future optimizer, but that future optimizer must be a separate explicit apply path with dry-run-by-default behavior, backups, rollback tests, and admin warnings.
