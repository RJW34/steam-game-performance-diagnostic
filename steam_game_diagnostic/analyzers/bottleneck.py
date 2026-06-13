"""Bottleneck analysis - CPU vs GPU bound detection and resource utilization."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import numpy as np


class BottleneckType(Enum):
    CPU_BOUND = "cpu_bound"
    GPU_BOUND = "gpu_bound"
    MEMORY_BOUND = "memory_bound"
    IO_BOUND = "io_bound"
    VRAM_BOUND = "vram_bound"
    THERMAL_THROTTLE = "thermal_throttle"
    POWER_THROTTLE = "power_throttle"
    BALANCED = "balanced"
    UNKNOWN = "unknown"


@dataclass
class ResourceMetrics:
    """Aggregated resource utilization metrics."""
    cpu_utilization: list[float] = field(default_factory=list)
    gpu_utilization: list[float] = field(default_factory=list)
    vram_used_mb: list[int] = field(default_factory=list)
    ram_used_mb: list[int] = field(default_factory=list)
    gpu_temperature: list[int] = field(default_factory=list)
    gpu_power_percent: list[float] = field(default_factory=list)
    disk_read_mb: list[float] = field(default_factory=list)
    disk_write_mb: list[float] = field(default_factory=list)


@dataclass
class BottleneckAnalysis:
    primary_bottleneck: BottleneckType = BottleneckType.UNKNOWN
    secondary_bottleneck: Optional[BottleneckType] = None
    confidence: float = 0.0

    cpu_bound_time_percent: float = 0.0
    gpu_bound_time_percent: float = 0.0
    balanced_time_percent: float = 0.0

    avg_cpu_utilization: float = 0.0
    avg_gpu_utilization: float = 0.0
    peak_cpu_utilization: float = 0.0
    peak_gpu_utilization: float = 0.0

    vram_utilization_percent: float = 0.0
    ram_pressure_detected: bool = False

    thermal_throttle_detected: bool = False
    power_throttle_detected: bool = False

    io_bottleneck_detected: bool = False
    io_wait_percent: float = 0.0

    detailed_findings: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


class BottleneckAnalyzer:
    """Analyzes system resource utilization to identify bottlenecks."""

    def __init__(
        self,
        vram_total_mb: int = 8192,
        ram_total_mb: int = 32768,
        thermal_threshold_c: int = 85,
    ):
        self.vram_total_mb = vram_total_mb
        self.ram_total_mb = ram_total_mb
        self.thermal_threshold = thermal_threshold_c

    def analyze(self, metrics: ResourceMetrics, frame_times: Optional[list[float]] = None) -> BottleneckAnalysis:
        """
        Analyze resource metrics to identify performance bottlenecks.

        Args:
            metrics: ResourceMetrics with utilization data
            frame_times: Optional frame time data for correlation

        Returns:
            BottleneckAnalysis with findings
        """
        result = BottleneckAnalysis()

        # CPU/GPU utilization analysis
        if metrics.cpu_utilization and metrics.gpu_utilization:
            cpu = np.array(metrics.cpu_utilization)
            gpu = np.array(metrics.gpu_utilization)

            result.avg_cpu_utilization = float(np.mean(cpu))
            result.avg_gpu_utilization = float(np.mean(gpu))
            result.peak_cpu_utilization = float(np.max(cpu))
            result.peak_gpu_utilization = float(np.max(gpu))

            # Classify each sample
            cpu_bound, gpu_bound, balanced = self._classify_samples(cpu, gpu)
            total = len(cpu)

            result.cpu_bound_time_percent = (cpu_bound / total) * 100
            result.gpu_bound_time_percent = (gpu_bound / total) * 100
            result.balanced_time_percent = (balanced / total) * 100

        # VRAM analysis
        if metrics.vram_used_mb:
            vram = np.array(metrics.vram_used_mb)
            result.vram_utilization_percent = (float(np.mean(vram)) / self.vram_total_mb) * 100

            if result.vram_utilization_percent > 90:
                result.detailed_findings.append(
                    f"VRAM usage critical: {result.vram_utilization_percent:.1f}% average"
                )

        # RAM pressure analysis
        if metrics.ram_used_mb:
            ram = np.array(metrics.ram_used_mb)
            ram_percent = (float(np.mean(ram)) / self.ram_total_mb) * 100

            if ram_percent > 85:
                result.ram_pressure_detected = True
                result.detailed_findings.append(
                    f"System RAM pressure detected: {ram_percent:.1f}% usage"
                )

        # Thermal throttling detection
        if metrics.gpu_temperature:
            temps = np.array(metrics.gpu_temperature)
            if np.max(temps) >= self.thermal_threshold:
                result.thermal_throttle_detected = True
                result.detailed_findings.append(
                    f"Thermal throttling detected: Peak {np.max(temps)}°C"
                )

        # Power throttling detection
        if metrics.gpu_power_percent:
            power = np.array(metrics.gpu_power_percent)
            if np.mean(power) > 95:
                result.power_throttle_detected = True
                result.detailed_findings.append(
                    f"GPU power limit reached: {np.mean(power):.1f}% average"
                )

        # I/O bottleneck detection
        if metrics.disk_read_mb:
            # High disk I/O during gameplay can indicate streaming issues
            read = np.array(metrics.disk_read_mb)
            spikes = np.sum(read > np.mean(read) * 3)

            if spikes > len(read) * 0.1:  # More than 10% of samples are spikes
                result.io_bottleneck_detected = True
                result.io_wait_percent = (spikes / len(read)) * 100
                result.detailed_findings.append(
                    f"Disk I/O spikes detected: {spikes} events"
                )

        # Determine primary bottleneck
        result.primary_bottleneck = self._determine_primary_bottleneck(result)
        result.secondary_bottleneck = self._determine_secondary_bottleneck(result)
        result.confidence = self._calculate_confidence(result)

        # Generate recommendations
        result.recommendations = self._generate_recommendations(result)

        return result

    def _classify_samples(
        self,
        cpu: np.ndarray,
        gpu: np.ndarray,
    ) -> tuple[int, int, int]:
        """Classify samples as CPU-bound, GPU-bound, or balanced."""
        cpu_bound = 0
        gpu_bound = 0
        balanced = 0

        for c, g in zip(cpu, gpu):
            if g > 95:
                if c < 70:
                    # GPU maxed, CPU not maxed = GPU bound
                    gpu_bound += 1
                else:
                    # Both high = balanced (limited by both)
                    balanced += 1
            elif c > 90:
                if g < 80:
                    # CPU high, GPU not maxed = CPU bound
                    cpu_bound += 1
                else:
                    balanced += 1
            elif g > 80 and c > 70:
                balanced += 1
            elif g > c:
                # GPU working harder
                if g > 70:
                    gpu_bound += 1
                else:
                    balanced += 1
            else:
                # CPU working harder
                if c > 70:
                    cpu_bound += 1
                else:
                    balanced += 1

        return cpu_bound, gpu_bound, balanced

    def _determine_primary_bottleneck(self, result: BottleneckAnalysis) -> BottleneckType:
        """Determine the primary bottleneck based on analysis."""
        # Check for throttling first (these override other issues)
        if result.thermal_throttle_detected:
            return BottleneckType.THERMAL_THROTTLE

        if result.power_throttle_detected:
            return BottleneckType.POWER_THROTTLE

        # Check memory bottlenecks
        if result.vram_utilization_percent > 95:
            return BottleneckType.VRAM_BOUND

        if result.ram_pressure_detected:
            return BottleneckType.MEMORY_BOUND

        # Check I/O
        if result.io_bottleneck_detected and result.io_wait_percent > 20:
            return BottleneckType.IO_BOUND

        # Check CPU vs GPU bound
        if result.gpu_bound_time_percent > 60:
            return BottleneckType.GPU_BOUND
        elif result.cpu_bound_time_percent > 60:
            return BottleneckType.CPU_BOUND
        elif result.balanced_time_percent > 50:
            return BottleneckType.BALANCED

        # If GPU utilization is consistently high
        if result.avg_gpu_utilization > 90:
            return BottleneckType.GPU_BOUND

        # If CPU utilization is consistently high
        if result.avg_cpu_utilization > 85:
            return BottleneckType.CPU_BOUND

        return BottleneckType.UNKNOWN

    def _determine_secondary_bottleneck(self, result: BottleneckAnalysis) -> Optional[BottleneckType]:
        """Determine secondary bottleneck if present."""
        primary = result.primary_bottleneck
        secondary_candidates = []

        if primary != BottleneckType.VRAM_BOUND and result.vram_utilization_percent > 85:
            secondary_candidates.append((BottleneckType.VRAM_BOUND, result.vram_utilization_percent))

        if primary != BottleneckType.IO_BOUND and result.io_bottleneck_detected:
            secondary_candidates.append((BottleneckType.IO_BOUND, result.io_wait_percent))

        if primary not in [BottleneckType.CPU_BOUND, BottleneckType.GPU_BOUND]:
            if result.cpu_bound_time_percent > 30:
                secondary_candidates.append((BottleneckType.CPU_BOUND, result.cpu_bound_time_percent))
            elif result.gpu_bound_time_percent > 30:
                secondary_candidates.append((BottleneckType.GPU_BOUND, result.gpu_bound_time_percent))

        if secondary_candidates:
            # Return the most significant secondary bottleneck
            secondary_candidates.sort(key=lambda x: x[1], reverse=True)
            return secondary_candidates[0][0]

        return None

    def _calculate_confidence(self, result: BottleneckAnalysis) -> float:
        """Calculate confidence level in the bottleneck determination."""
        confidence = 50.0  # Base confidence

        # More data points increase confidence
        if result.cpu_bound_time_percent + result.gpu_bound_time_percent + result.balanced_time_percent > 0:
            confidence += 20

        # Clear bottleneck identification increases confidence
        percentages = [
            result.cpu_bound_time_percent,
            result.gpu_bound_time_percent,
            result.balanced_time_percent,
        ]
        max_percent = max(percentages) if percentages else 0

        if max_percent > 70:
            confidence += 20
        elif max_percent > 50:
            confidence += 10

        # Throttling detection is high confidence
        if result.thermal_throttle_detected or result.power_throttle_detected:
            confidence += 15

        # VRAM saturation is clear
        if result.vram_utilization_percent > 95:
            confidence += 15

        return min(100.0, confidence)

    def _generate_recommendations(self, result: BottleneckAnalysis) -> list[str]:
        """Generate optimization recommendations based on bottleneck analysis."""
        recommendations = []

        if result.primary_bottleneck == BottleneckType.GPU_BOUND:
            recommendations.extend([
                "Consider lowering resolution or render scale",
                "Reduce graphics quality settings (shadows, effects, AA)",
                "Check for unnecessary post-processing effects",
                "Ensure GPU drivers are up to date",
            ])

        elif result.primary_bottleneck == BottleneckType.CPU_BOUND:
            recommendations.extend([
                "Set game process affinity to performance cores (P-cores)",
                "Reduce NPC count or simulation complexity if possible",
                "Close background applications",
                "Consider disabling Steam overlay",
                "Check for single-threaded bottlenecks in specific game features",
            ])

        elif result.primary_bottleneck == BottleneckType.VRAM_BOUND:
            recommendations.extend([
                "Lower texture quality settings",
                "Reduce resolution or render scale",
                "Disable high VRAM features (4K textures, ray tracing)",
                "Check for memory leaks (VRAM usage growing over time)",
            ])

        elif result.primary_bottleneck == BottleneckType.MEMORY_BOUND:
            recommendations.extend([
                "Close memory-heavy background applications",
                "Check for memory leaks in the game",
                "Verify pagefile size is adequate",
                "Consider RAM upgrade if frequently hitting limits",
            ])

        elif result.primary_bottleneck == BottleneckType.IO_BOUND:
            recommendations.extend([
                "Move game installation to SSD if on HDD",
                "Ensure SSD has adequate free space (>10%)",
                "Check for disk fragmentation (if applicable)",
                "Disable real-time antivirus scanning for game folder",
            ])

        elif result.primary_bottleneck == BottleneckType.THERMAL_THROTTLE:
            recommendations.extend([
                "Improve case airflow and cooling",
                "Clean dust from GPU heatsink and fans",
                "Consider repasting GPU thermal compound",
                "Lower power target in GPU tuning software",
                "Increase fan curve aggressiveness",
            ])

        elif result.primary_bottleneck == BottleneckType.POWER_THROTTLE:
            recommendations.extend([
                "Increase GPU power limit if thermal headroom exists",
                "Undervolt GPU to reduce power while maintaining clocks",
                "Check PSU capacity is adequate for system",
            ])

        return recommendations


def correlate_bottleneck_with_stutters(
    bottleneck_analysis: BottleneckAnalysis,
    stutter_timestamps: list[float],
    resource_timestamps: list[float],
    metrics: ResourceMetrics,
) -> dict:
    """Correlate stutters with resource state at time of stutter."""
    correlations = {
        "cpu_spikes_at_stutter": 0,
        "gpu_drops_at_stutter": 0,
        "io_spikes_at_stutter": 0,
        "vram_pressure_at_stutter": 0,
        "thermal_at_stutter": 0,
    }

    if not stutter_timestamps or not resource_timestamps:
        return correlations

    # Find nearest resource sample for each stutter
    for stutter_time in stutter_timestamps:
        # Find nearest timestamp
        idx = min(
            range(len(resource_timestamps)),
            key=lambda i: abs(resource_timestamps[i] - stutter_time)
        )

        # Check resource state at this time
        if metrics.cpu_utilization and idx < len(metrics.cpu_utilization):
            if metrics.cpu_utilization[idx] > 95:
                correlations["cpu_spikes_at_stutter"] += 1

        if metrics.gpu_utilization and idx < len(metrics.gpu_utilization):
            if metrics.gpu_utilization[idx] < 50:  # GPU drop
                correlations["gpu_drops_at_stutter"] += 1

        if metrics.disk_read_mb and idx < len(metrics.disk_read_mb):
            avg_io = np.mean(metrics.disk_read_mb)
            if metrics.disk_read_mb[idx] > avg_io * 2:
                correlations["io_spikes_at_stutter"] += 1

        if metrics.vram_used_mb and idx < len(metrics.vram_used_mb):
            if metrics.vram_used_mb[idx] > bottleneck_analysis.vram_utilization_percent * 0.95:
                correlations["vram_pressure_at_stutter"] += 1

        if metrics.gpu_temperature and idx < len(metrics.gpu_temperature):
            if metrics.gpu_temperature[idx] > 85:
                correlations["thermal_at_stutter"] += 1

    return correlations
