# Integration Contract

The stable public contract is a JSON sample in and a JSON diagnostic report out.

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

- system/game snapshots when provided
- frame-time analysis
- bottleneck analysis
- spike correlation
- engine info
- ranked hypotheses
- raw collector/sample values copied under `collector_results`

No optimizer action is applied by this contract.
