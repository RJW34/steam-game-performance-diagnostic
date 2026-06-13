"""Frame time analysis - stutter detection, bound classification."""
from dataclasses import dataclass, field
from typing import Optional
import numpy as np


@dataclass
class StutterEvent:
    timestamp: float
    frame_time_ms: float
    severity: str  # minor, moderate, severe
    expected_ms: float
    deviation_percent: float


@dataclass
class FrameTimeAnalysis:
    # Basic statistics
    frame_count: int = 0
    duration_seconds: float = 0.0

    # FPS metrics
    fps_average: float = 0.0
    fps_median: float = 0.0
    fps_1_percent_low: float = 0.0
    fps_01_percent_low: float = 0.0
    fps_min: float = 0.0
    fps_max: float = 0.0

    # Frame time metrics (ms)
    frame_time_average: float = 0.0
    frame_time_median: float = 0.0
    frame_time_99th: float = 0.0
    frame_time_999th: float = 0.0
    frame_time_std_dev: float = 0.0

    # Consistency metrics
    consistency_score: float = 0.0  # 0-100, higher is better
    variance_coefficient: float = 0.0

    # Stutter analysis
    stutter_count: int = 0
    stutters: list[StutterEvent] = field(default_factory=list)
    stutter_density: float = 0.0  # stutters per minute

    # Bound classification
    cpu_bound_percent: float = 0.0
    gpu_bound_percent: float = 0.0
    balanced_percent: float = 0.0

    # Frame pacing
    frame_pacing_score: float = 0.0  # 0-100
    irregular_frames: int = 0


class FrameTimeAnalyzer:
    """Analyzes frame timing data for performance characteristics."""

    def __init__(self, target_fps: int = 144):
        self.target_fps = target_fps
        self.target_frame_time = 1000.0 / target_fps

    def analyze(
        self,
        frame_times: list[float],
        gpu_utilization: Optional[list[float]] = None,
        cpu_utilization: Optional[list[float]] = None,
    ) -> FrameTimeAnalysis:
        """
        Analyze frame timing data.

        Args:
            frame_times: List of frame times in milliseconds
            gpu_utilization: Optional list of GPU utilization percentages
            cpu_utilization: Optional list of CPU utilization percentages

        Returns:
            FrameTimeAnalysis with comprehensive metrics
        """
        result = FrameTimeAnalysis()

        if not frame_times or len(frame_times) < 10:
            return result

        # Convert to numpy for efficient calculations
        times = np.array(frame_times, dtype=np.float64)
        times = times[times > 0]  # Filter invalid values

        if len(times) < 10:
            return result

        result.frame_count = len(times)
        result.duration_seconds = np.sum(times) / 1000.0

        # Basic frame time statistics
        result.frame_time_average = float(np.mean(times))
        result.frame_time_median = float(np.median(times))
        result.frame_time_std_dev = float(np.std(times))

        # Percentiles
        result.frame_time_99th = float(np.percentile(times, 99))
        result.frame_time_999th = float(np.percentile(times, 99.9))

        # FPS calculations
        fps_values = 1000.0 / times
        result.fps_average = float(np.mean(fps_values))
        result.fps_median = float(np.median(fps_values))
        result.fps_min = float(np.min(fps_values))
        result.fps_max = float(np.max(fps_values))

        # 1% and 0.1% lows (worst percentiles)
        sorted_fps = np.sort(fps_values)
        n = len(sorted_fps)
        result.fps_1_percent_low = float(np.mean(sorted_fps[:max(1, n // 100)]))
        result.fps_01_percent_low = float(np.mean(sorted_fps[:max(1, n // 1000)]))

        # Consistency metrics
        result.variance_coefficient = (result.frame_time_std_dev / result.frame_time_average) * 100
        result.consistency_score = max(0, 100 - result.variance_coefficient * 5)

        # Stutter detection
        result.stutters = self._detect_stutters(times, result.frame_time_average)
        result.stutter_count = len(result.stutters)

        if result.duration_seconds > 0:
            result.stutter_density = (result.stutter_count / result.duration_seconds) * 60

        # Frame pacing analysis
        result.frame_pacing_score, result.irregular_frames = self._analyze_frame_pacing(times)

        # Bound classification (if utilization data available)
        if gpu_utilization and cpu_utilization:
            result.cpu_bound_percent, result.gpu_bound_percent, result.balanced_percent = \
                self._classify_bound(gpu_utilization, cpu_utilization, times)

        return result

    def _detect_stutters(self, frame_times: np.ndarray, avg_frame_time: float) -> list[StutterEvent]:
        """Detect stutter events in frame time data."""
        stutters = []

        # Thresholds for stutter severity
        minor_threshold = avg_frame_time * 1.5
        moderate_threshold = avg_frame_time * 2.0
        severe_threshold = avg_frame_time * 3.0

        cumulative_time = 0.0

        for i, ft in enumerate(frame_times):
            if ft > minor_threshold:
                deviation = ((ft - avg_frame_time) / avg_frame_time) * 100

                if ft >= severe_threshold:
                    severity = "severe"
                elif ft >= moderate_threshold:
                    severity = "moderate"
                else:
                    severity = "minor"

                stutters.append(StutterEvent(
                    timestamp=cumulative_time / 1000.0,
                    frame_time_ms=float(ft),
                    severity=severity,
                    expected_ms=avg_frame_time,
                    deviation_percent=float(deviation),
                ))

            cumulative_time += ft

        return stutters

    def _analyze_frame_pacing(self, frame_times: np.ndarray) -> tuple[float, int]:
        """Analyze frame pacing consistency."""
        if len(frame_times) < 2:
            return 100.0, 0

        # Calculate frame-to-frame differences
        diffs = np.abs(np.diff(frame_times))

        # A well-paced game should have minimal frame-to-frame variation
        avg_diff = np.mean(diffs)
        target_diff = 0  # Ideally 0 variation

        # Score based on average deviation
        # Perfect pacing = 100, score decreases with variation
        avg_frame_time = np.mean(frame_times)
        normalized_diff = (avg_diff / avg_frame_time) * 100

        pacing_score = max(0, 100 - normalized_diff * 10)

        # Count irregular frames (> 20% change from previous)
        irregular_count = np.sum(diffs > avg_frame_time * 0.2)

        return float(pacing_score), int(irregular_count)

    def _classify_bound(
        self,
        gpu_util: list[float],
        cpu_util: list[float],
        frame_times: np.ndarray,
    ) -> tuple[float, float, float]:
        """
        Classify frames as CPU-bound, GPU-bound, or balanced.

        Heuristics:
        - GPU-bound: GPU util > 95% and CPU util < 80%
        - CPU-bound: CPU util > 95% and GPU util < 80%
        - Balanced: Both high or both moderate
        """
        if not gpu_util or not cpu_util:
            return 0.0, 0.0, 0.0

        # Align lengths
        min_len = min(len(gpu_util), len(cpu_util), len(frame_times))
        gpu = np.array(gpu_util[:min_len])
        cpu = np.array(cpu_util[:min_len])

        gpu_bound_frames = 0
        cpu_bound_frames = 0
        balanced_frames = 0

        for g, c in zip(gpu, cpu):
            if g > 95 and c < 80:
                gpu_bound_frames += 1
            elif c > 95 and g < 80:
                cpu_bound_frames += 1
            else:
                balanced_frames += 1

        total = len(gpu)
        if total == 0:
            return 0.0, 0.0, 0.0

        return (
            (cpu_bound_frames / total) * 100,
            (gpu_bound_frames / total) * 100,
            (balanced_frames / total) * 100,
        )

    def compare_sessions(
        self,
        baseline: FrameTimeAnalysis,
        current: FrameTimeAnalysis,
    ) -> dict:
        """Compare two analysis sessions and report differences."""
        return {
            "fps_change": {
                "average": current.fps_average - baseline.fps_average,
                "1_percent_low": current.fps_1_percent_low - baseline.fps_1_percent_low,
                "percent_change": ((current.fps_average - baseline.fps_average) / baseline.fps_average * 100)
                                 if baseline.fps_average > 0 else 0,
            },
            "consistency_change": current.consistency_score - baseline.consistency_score,
            "stutter_change": {
                "count": current.stutter_count - baseline.stutter_count,
                "density": current.stutter_density - baseline.stutter_density,
            },
            "improved": current.fps_average > baseline.fps_average and
                       current.stutter_count <= baseline.stutter_count,
        }

    def get_recommendations(self, analysis: FrameTimeAnalysis) -> list[dict]:
        """Generate optimization recommendations based on analysis."""
        recommendations = []

        # Check for stutter issues
        if analysis.stutter_density > 5:  # More than 5 stutters per minute
            recommendations.append({
                "issue": "High stutter frequency",
                "severity": "high",
                "metric": f"{analysis.stutter_density:.1f} stutters/min",
                "suggestions": [
                    "Check for background processes",
                    "Verify shader cache is populated",
                    "Monitor disk I/O during gameplay",
                    "Consider disabling fullscreen optimizations",
                ],
            })

        # Check frame pacing
        if analysis.frame_pacing_score < 70:
            recommendations.append({
                "issue": "Poor frame pacing",
                "severity": "medium",
                "metric": f"Score: {analysis.frame_pacing_score:.0f}/100",
                "suggestions": [
                    "Enable VSync or frame rate limiter",
                    "Check for driver-level frame queuing",
                    "Test different present modes",
                ],
            })

        # Check 1% lows
        if analysis.fps_1_percent_low < analysis.fps_average * 0.5:
            recommendations.append({
                "issue": "Large FPS drops",
                "severity": "high",
                "metric": f"1% low: {analysis.fps_1_percent_low:.0f} vs avg: {analysis.fps_average:.0f}",
                "suggestions": [
                    "Profile specific game areas/scenes",
                    "Check for thermal throttling",
                    "Monitor memory usage spikes",
                ],
            })

        # Check consistency
        if analysis.consistency_score < 80:
            recommendations.append({
                "issue": "Inconsistent frame times",
                "severity": "medium",
                "metric": f"Consistency: {analysis.consistency_score:.0f}%",
                "suggestions": [
                    "Set process priority to High",
                    "Disable dynamic resolution if enabled",
                    "Check CPU thread affinity",
                ],
            })

        # Check if hitting target
        if analysis.fps_average < self.target_fps * 0.9:
            recommendations.append({
                "issue": f"Below target {self.target_fps} FPS",
                "severity": "medium" if analysis.fps_average > self.target_fps * 0.7 else "high",
                "metric": f"Average: {analysis.fps_average:.0f} FPS",
                "suggestions": [
                    "Lower graphics settings",
                    "Check resolution scale",
                    "Verify GPU is being fully utilized",
                ],
            })

        return recommendations
