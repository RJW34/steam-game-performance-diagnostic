# Public Extraction Provenance

This seed was generated from the cleaned audit checkout of `RJW34/SteamGameDiagnostic`.

## Included

- Frame-time analysis.
- Bottleneck classification.
- Spike correlation.
- Engine detection from supplied module/path evidence.
- Recommendation hypothesis generation.
- JSON report generation.
- Synthetic fixture and unit tests.

## Excluded

- `src/optimizers/registry.py`: writes Windows registry values.
- `src/optimizers/config.py`: rewrites game config files.
- `src/optimizers/launch_args.py`: writes Steam launch options.
- `src/optimizers/nvidia.py`: can change NVIDIA persistence mode.
- Live process/thread mutation helpers.
- Local captures, generated reports, binaries, and private agent notes.

The extraction intentionally prefers fresh history over publishing the predecessor repository in place.
