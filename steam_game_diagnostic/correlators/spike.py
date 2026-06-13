"""Spike correlation - match performance spikes to system events."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import numpy as np


class SpikeType(Enum):
    FRAME_TIME = "frame_time"
    CPU_SPIKE = "cpu_spike"
    GPU_DROP = "gpu_drop"
    MEMORY_SPIKE = "memory_spike"
    IO_SPIKE = "io_spike"
    THERMAL_EVENT = "thermal_event"


class SpikeCause(Enum):
    SHADER_COMPILATION = "shader_compilation"
    ASSET_STREAMING = "asset_streaming"
    GARBAGE_COLLECTION = "garbage_collection"
    THERMAL_THROTTLE = "thermal_throttle"
    POWER_THROTTLE = "power_throttle"
    CONTEXT_SWITCH = "context_switch"
    BACKGROUND_PROCESS = "background_process"
    DRIVER_OPERATION = "driver_operation"
    MEMORY_PRESSURE = "memory_pressure"
    DISK_IO = "disk_io"
    UNKNOWN = "unknown"


@dataclass
class Spike:
    timestamp: float
    spike_type: SpikeType
    severity: float  # 0-1 scale
    duration_ms: float
    value: float
    baseline: float


@dataclass
class CorrelatedSpike:
    spike: Spike
    probable_cause: SpikeCause
    confidence: float  # 0-1
    evidence: list[str] = field(default_factory=list)
    related_metrics: dict = field(default_factory=dict)


@dataclass
class SpikeAnalysis:
    total_spikes: int = 0
    spikes_by_type: dict[SpikeType, int] = field(default_factory=dict)
    spikes_by_cause: dict[SpikeCause, int] = field(default_factory=dict)
    correlated_spikes: list[CorrelatedSpike] = field(default_factory=list)

    avg_spike_duration_ms: float = 0.0
    max_spike_duration_ms: float = 0.0

    pattern_detected: str = ""  # e.g., "periodic", "scene_transition", "random"
    pattern_interval_s: float = 0.0

    findings: list[str] = field(default_factory=list)


class SpikeCorrelator:
    """Correlates performance spikes with potential causes."""

    def __init__(
        self,
        frame_time_threshold_multiplier: float = 2.0,
        cpu_spike_threshold: float = 95.0,
        io_spike_threshold_multiplier: float = 3.0,
    ):
        self.frame_time_threshold = frame_time_threshold_multiplier
        self.cpu_spike_threshold = cpu_spike_threshold
        self.io_spike_threshold = io_spike_threshold_multiplier

    def analyze(
        self,
        frame_times: list[float],
        timestamps: list[float],
        cpu_util: Optional[list[float]] = None,
        gpu_util: Optional[list[float]] = None,
        io_read: Optional[list[float]] = None,
        gpu_temp: Optional[list[int]] = None,
        gpu_power: Optional[list[float]] = None,
    ) -> SpikeAnalysis:
        """
        Analyze time-series data to detect and correlate spikes.

        Args:
            frame_times: Frame time samples in ms
            timestamps: Timestamps for each sample
            cpu_util: CPU utilization percentages
            gpu_util: GPU utilization percentages
            io_read: Disk read MB/s
            gpu_temp: GPU temperature samples
            gpu_power: GPU power percentage samples

        Returns:
            SpikeAnalysis with correlated findings
        """
        result = SpikeAnalysis()

        if not frame_times or len(frame_times) < 10:
            return result

        # Detect spikes in each metric
        frame_spikes = self._detect_frame_time_spikes(frame_times, timestamps)
        cpu_spikes = self._detect_cpu_spikes(cpu_util, timestamps) if cpu_util else []
        gpu_drops = self._detect_gpu_drops(gpu_util, timestamps) if gpu_util else []
        io_spikes = self._detect_io_spikes(io_read, timestamps) if io_read else []
        thermal_events = self._detect_thermal_events(gpu_temp, timestamps) if gpu_temp else []

        all_spikes = frame_spikes + cpu_spikes + gpu_drops + io_spikes + thermal_events

        result.total_spikes = len(all_spikes)

        # Count by type
        for spike in all_spikes:
            result.spikes_by_type[spike.spike_type] = \
                result.spikes_by_type.get(spike.spike_type, 0) + 1

        # Correlate spikes with causes
        for spike in frame_spikes:
            correlated = self._correlate_spike(
                spike,
                cpu_util=cpu_util,
                gpu_util=gpu_util,
                io_read=io_read,
                gpu_temp=gpu_temp,
                gpu_power=gpu_power,
                timestamps=timestamps,
            )
            result.correlated_spikes.append(correlated)
            result.spikes_by_cause[correlated.probable_cause] = \
                result.spikes_by_cause.get(correlated.probable_cause, 0) + 1

        # Calculate duration statistics
        if frame_spikes:
            durations = [s.duration_ms for s in frame_spikes]
            result.avg_spike_duration_ms = float(np.mean(durations))
            result.max_spike_duration_ms = float(np.max(durations))

        # Detect patterns
        result.pattern_detected, result.pattern_interval_s = \
            self._detect_pattern(frame_spikes)

        # Generate findings
        result.findings = self._generate_findings(result)

        return result

    def _detect_frame_time_spikes(
        self,
        frame_times: list[float],
        timestamps: list[float],
    ) -> list[Spike]:
        """Detect spikes in frame time data."""
        spikes = []
        ft = np.array(frame_times)
        baseline = float(np.median(ft))
        threshold = baseline * self.frame_time_threshold

        i = 0
        while i < len(ft):
            if ft[i] > threshold:
                # Found a spike, measure its extent
                start_idx = i
                spike_values = [ft[i]]

                while i + 1 < len(ft) and ft[i + 1] > baseline * 1.5:
                    i += 1
                    spike_values.append(ft[i])

                duration = sum(spike_values)
                severity = min(1.0, (max(spike_values) - baseline) / (baseline * 5))

                spikes.append(Spike(
                    timestamp=timestamps[start_idx] if timestamps else 0,
                    spike_type=SpikeType.FRAME_TIME,
                    severity=severity,
                    duration_ms=duration,
                    value=max(spike_values),
                    baseline=baseline,
                ))
            i += 1

        return spikes

    def _detect_cpu_spikes(
        self,
        cpu_util: list[float],
        timestamps: list[float],
    ) -> list[Spike]:
        """Detect CPU utilization spikes."""
        spikes = []
        cpu = np.array(cpu_util)

        for i, val in enumerate(cpu):
            if val >= self.cpu_spike_threshold:
                spikes.append(Spike(
                    timestamp=timestamps[i] if timestamps and i < len(timestamps) else 0,
                    spike_type=SpikeType.CPU_SPIKE,
                    severity=(val - 90) / 10,
                    duration_ms=0,  # Single sample
                    value=val,
                    baseline=float(np.median(cpu)),
                ))

        return spikes

    def _detect_gpu_drops(
        self,
        gpu_util: list[float],
        timestamps: list[float],
    ) -> list[Spike]:
        """Detect GPU utilization drops (indicates CPU bottleneck)."""
        spikes = []
        gpu = np.array(gpu_util)
        baseline = float(np.median(gpu))

        # Look for sudden drops
        for i in range(1, len(gpu)):
            if gpu[i] < baseline * 0.5 and gpu[i - 1] > baseline * 0.8:
                spikes.append(Spike(
                    timestamp=timestamps[i] if timestamps and i < len(timestamps) else 0,
                    spike_type=SpikeType.GPU_DROP,
                    severity=(baseline - gpu[i]) / baseline,
                    duration_ms=0,
                    value=gpu[i],
                    baseline=baseline,
                ))

        return spikes

    def _detect_io_spikes(
        self,
        io_read: list[float],
        timestamps: list[float],
    ) -> list[Spike]:
        """Detect disk I/O spikes."""
        spikes = []
        io = np.array(io_read)
        baseline = float(np.median(io)) if len(io) > 0 else 0
        threshold = max(baseline * self.io_spike_threshold, 50)  # At least 50 MB/s

        for i, val in enumerate(io):
            if val > threshold:
                spikes.append(Spike(
                    timestamp=timestamps[i] if timestamps and i < len(timestamps) else 0,
                    spike_type=SpikeType.IO_SPIKE,
                    severity=min(1.0, val / 200),  # Normalize to ~200 MB/s
                    duration_ms=0,
                    value=val,
                    baseline=baseline,
                ))

        return spikes

    def _detect_thermal_events(
        self,
        gpu_temp: list[int],
        timestamps: list[float],
    ) -> list[Spike]:
        """Detect thermal throttling events."""
        spikes = []
        temps = np.array(gpu_temp)
        thermal_limit = 85

        for i, val in enumerate(temps):
            if val >= thermal_limit:
                spikes.append(Spike(
                    timestamp=timestamps[i] if timestamps and i < len(timestamps) else 0,
                    spike_type=SpikeType.THERMAL_EVENT,
                    severity=min(1.0, (val - thermal_limit) / 15),
                    duration_ms=0,
                    value=float(val),
                    baseline=float(np.median(temps)),
                ))

        return spikes

    def _correlate_spike(
        self,
        spike: Spike,
        cpu_util: Optional[list[float]],
        gpu_util: Optional[list[float]],
        io_read: Optional[list[float]],
        gpu_temp: Optional[list[int]],
        gpu_power: Optional[list[float]],
        timestamps: list[float],
    ) -> CorrelatedSpike:
        """Determine the most likely cause of a spike."""
        evidence = []
        probable_cause = SpikeCause.UNKNOWN
        confidence = 0.3

        # Find index nearest to spike timestamp
        if timestamps:
            idx = min(
                range(len(timestamps)),
                key=lambda i: abs(timestamps[i] - spike.timestamp)
            )
        else:
            idx = 0

        related = {}

        # Check each potential cause
        # 1. Thermal throttling
        if gpu_temp and idx < len(gpu_temp) and gpu_temp[idx] > 85:
            probable_cause = SpikeCause.THERMAL_THROTTLE
            confidence = 0.9
            evidence.append(f"GPU temperature at {gpu_temp[idx]}°C")
            related["gpu_temp"] = gpu_temp[idx]

        # 2. Power throttling
        elif gpu_power and idx < len(gpu_power) and gpu_power[idx] > 98:
            probable_cause = SpikeCause.POWER_THROTTLE
            confidence = 0.85
            evidence.append(f"GPU power at {gpu_power[idx]:.1f}%")
            related["gpu_power"] = gpu_power[idx]

        # 3. I/O spike (asset streaming)
        elif io_read and idx < len(io_read):
            median_io = np.median(io_read)
            if io_read[idx] > median_io * 3:
                probable_cause = SpikeCause.ASSET_STREAMING
                confidence = 0.75
                evidence.append(f"Disk read spike: {io_read[idx]:.1f} MB/s")
                related["io_read"] = io_read[idx]

        # 4. GPU starving (CPU bottleneck or shader compilation)
        elif gpu_util and idx < len(gpu_util):
            if gpu_util[idx] < 50 and (not cpu_util or cpu_util[idx] > 80):
                # GPU not busy but CPU is - likely CPU bound
                probable_cause = SpikeCause.SHADER_COMPILATION
                confidence = 0.6
                evidence.append(f"GPU util dropped to {gpu_util[idx]:.1f}%")
                if cpu_util:
                    evidence.append(f"CPU at {cpu_util[idx]:.1f}%")
                related["gpu_util"] = gpu_util[idx]

        # 5. CPU spike alone
        elif cpu_util and idx < len(cpu_util) and cpu_util[idx] > 95:
            probable_cause = SpikeCause.CONTEXT_SWITCH
            confidence = 0.5
            evidence.append(f"CPU spike: {cpu_util[idx]:.1f}%")
            related["cpu_util"] = cpu_util[idx]

        # Default: unknown
        if probable_cause == SpikeCause.UNKNOWN:
            evidence.append("No clear correlation found")

        return CorrelatedSpike(
            spike=spike,
            probable_cause=probable_cause,
            confidence=confidence,
            evidence=evidence,
            related_metrics=related,
        )

    def _detect_pattern(self, spikes: list[Spike]) -> tuple[str, float]:
        """Detect if spikes follow a pattern."""
        if len(spikes) < 3:
            return "insufficient_data", 0.0

        timestamps = [s.timestamp for s in spikes]
        intervals = np.diff(timestamps)

        if len(intervals) < 2:
            return "insufficient_data", 0.0

        mean_interval = float(np.mean(intervals))
        std_interval = float(np.std(intervals))

        # Check for periodic pattern
        if std_interval < mean_interval * 0.3:
            return "periodic", mean_interval

        # Check for clustering
        if std_interval > mean_interval * 2:
            return "clustered", 0.0

        return "random", 0.0

    def _generate_findings(self, result: SpikeAnalysis) -> list[str]:
        """Generate human-readable findings."""
        findings = []

        if result.total_spikes == 0:
            findings.append("No significant performance spikes detected")
            return findings

        findings.append(f"Detected {result.total_spikes} performance spikes")

        # Report by cause
        if result.spikes_by_cause:
            top_cause = max(result.spikes_by_cause, key=result.spikes_by_cause.get)
            count = result.spikes_by_cause[top_cause]
            findings.append(f"Most common cause: {top_cause.value} ({count} occurrences)")

        # Pattern findings
        if result.pattern_detected == "periodic":
            findings.append(
                f"Periodic stuttering detected every {result.pattern_interval_s:.1f}s"
            )
        elif result.pattern_detected == "clustered":
            findings.append("Stutters occur in clusters (likely scene transitions)")

        # Duration findings
        if result.max_spike_duration_ms > 100:
            findings.append(
                f"Severe stutters detected (up to {result.max_spike_duration_ms:.0f}ms)"
            )

        return findings
