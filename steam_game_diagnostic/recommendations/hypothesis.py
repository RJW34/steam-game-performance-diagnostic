"""Optimization hypothesis generator - creates ranked optimization suggestions."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from ..analyzers.bottleneck import BottleneckAnalysis, BottleneckType
from ..analyzers.frame_time import FrameTimeAnalysis
from ..analyzers.thread import ThreadAnalysis
from ..analyzers.engine import EngineInfo
from ..correlators.spike import SpikeAnalysis, SpikeCause


class OptimizationType(Enum):
    CONFIG = "config"
    LAUNCH_ARG = "launch_arg"
    REGISTRY = "registry"
    NVIDIA_PROFILE = "nvidia_profile"
    SYSTEM = "system"
    HARDWARE = "hardware"


class RiskLevel(Enum):
    SAFE = "safe"  # Easily reversible, config-only
    LOW = "low"  # Reversible, minor system changes
    MEDIUM = "medium"  # Requires some care to revert
    HIGH = "high"  # Significant changes, backup recommended


@dataclass
class OptimizationHypothesis:
    """A single optimization suggestion with evidence and risk assessment."""
    title: str
    description: str
    optimization_type: OptimizationType
    risk_level: RiskLevel

    # Scoring
    expected_impact: float  # 0-1 scale
    confidence: float  # 0-1 scale
    priority_score: float = 0.0  # Calculated: impact * confidence / risk

    # Evidence
    evidence: list[str] = field(default_factory=list)
    related_metrics: dict = field(default_factory=dict)

    # Implementation
    implementation_steps: list[str] = field(default_factory=list)
    rollback_steps: list[str] = field(default_factory=list)

    # Validation
    validation_method: str = ""
    expected_outcome: str = ""

    def calculate_priority(self):
        """Calculate priority score based on impact, confidence, and risk."""
        risk_penalty = {
            RiskLevel.SAFE: 1.0,
            RiskLevel.LOW: 0.9,
            RiskLevel.MEDIUM: 0.7,
            RiskLevel.HIGH: 0.5,
        }
        self.priority_score = (
            self.expected_impact * self.confidence * risk_penalty[self.risk_level]
        )


@dataclass
class HypothesisReport:
    """Collection of optimization hypotheses with summary."""
    hypotheses: list[OptimizationHypothesis] = field(default_factory=list)
    primary_bottleneck: str = ""
    quick_wins: list[str] = field(default_factory=list)
    summary: str = ""


class HypothesisGenerator:
    """
    Generates optimization hypotheses based on diagnostic analysis.

    This is the core intelligence that synthesizes findings from all
    analyzers and generates actionable optimization suggestions.
    """

    def __init__(self):
        self._hypotheses: list[OptimizationHypothesis] = []

    def generate(
        self,
        bottleneck: Optional[BottleneckAnalysis] = None,
        frame_time: Optional[FrameTimeAnalysis] = None,
        thread: Optional[ThreadAnalysis] = None,
        engine: Optional[EngineInfo] = None,
        spike: Optional[SpikeAnalysis] = None,
    ) -> HypothesisReport:
        """
        Generate optimization hypotheses from analysis results.

        Args:
            bottleneck: Bottleneck analysis results
            frame_time: Frame time analysis results
            thread: Thread analysis results
            engine: Detected engine information
            spike: Spike correlation results

        Returns:
            HypothesisReport with ranked optimization suggestions
        """
        self._hypotheses = []

        # Generate hypotheses based on each analysis type
        if bottleneck:
            self._generate_bottleneck_hypotheses(bottleneck)

        if frame_time:
            self._generate_frame_time_hypotheses(frame_time)

        if thread:
            self._generate_thread_hypotheses(thread)

        if engine:
            self._generate_engine_hypotheses(engine, bottleneck)

        if spike:
            self._generate_spike_hypotheses(spike)

        # Always add general optimizations
        self._generate_general_hypotheses()

        # Calculate priorities and sort
        for h in self._hypotheses:
            h.calculate_priority()

        self._hypotheses.sort(key=lambda h: h.priority_score, reverse=True)

        # Generate report
        report = HypothesisReport(
            hypotheses=self._hypotheses,
            primary_bottleneck=bottleneck.primary_bottleneck.value if bottleneck else "unknown",
        )

        # Identify quick wins (high priority, safe)
        report.quick_wins = [
            h.title for h in self._hypotheses[:5]
            if h.risk_level in [RiskLevel.SAFE, RiskLevel.LOW]
        ]

        # Generate summary
        report.summary = self._generate_summary(report)

        return report

    def _generate_bottleneck_hypotheses(self, analysis: BottleneckAnalysis):
        """Generate hypotheses based on bottleneck analysis."""

        if analysis.primary_bottleneck == BottleneckType.GPU_BOUND:
            self._hypotheses.append(OptimizationHypothesis(
                title="Reduce render resolution",
                description="Lower internal rendering resolution to reduce GPU load",
                optimization_type=OptimizationType.CONFIG,
                risk_level=RiskLevel.SAFE,
                expected_impact=0.7,
                confidence=0.9,
                evidence=[
                    f"GPU utilization at {analysis.avg_gpu_utilization:.1f}%",
                    f"GPU-bound {analysis.gpu_bound_time_percent:.1f}% of time",
                ],
                implementation_steps=[
                    "Open game graphics settings",
                    "Reduce resolution scale/render percentage to 80-90%",
                    "Or reduce overall resolution",
                ],
                validation_method="Monitor GPU utilization and FPS after change",
                expected_outcome="10-30% FPS improvement with minor visual reduction",
            ))

            self._hypotheses.append(OptimizationHypothesis(
                title="Disable heavy post-processing",
                description="Turn off motion blur, depth of field, ambient occlusion",
                optimization_type=OptimizationType.CONFIG,
                risk_level=RiskLevel.SAFE,
                expected_impact=0.4,
                confidence=0.85,
                evidence=[
                    "GPU-bound workload",
                    "Post-processing effects are GPU-intensive",
                ],
                implementation_steps=[
                    "Open graphics settings",
                    "Disable: Motion Blur, Depth of Field",
                    "Lower: Ambient Occlusion, Bloom quality",
                ],
                validation_method="Compare GPU utilization before/after",
                expected_outcome="5-15% FPS improvement",
            ))

        elif analysis.primary_bottleneck == BottleneckType.CPU_BOUND:
            self._hypotheses.append(OptimizationHypothesis(
                title="Set process priority to High",
                description="Increase game process priority for CPU scheduling",
                optimization_type=OptimizationType.SYSTEM,
                risk_level=RiskLevel.LOW,
                expected_impact=0.3,
                confidence=0.7,
                evidence=[
                    f"CPU utilization at {analysis.avg_cpu_utilization:.1f}%",
                    f"CPU-bound {analysis.cpu_bound_time_percent:.1f}% of time",
                ],
                implementation_steps=[
                    "Open Task Manager",
                    "Find game process",
                    "Right-click > Set Priority > High",
                    "Or add to Steam launch options: start /high",
                ],
                rollback_steps=["Set priority back to Normal in Task Manager"],
                validation_method="Monitor 1% lows and stutter frequency",
                expected_outcome="Improved frame consistency, fewer micro-stutters",
            ))

            self._hypotheses.append(OptimizationHypothesis(
                title="Optimize CPU affinity for hybrid CPU",
                description="Pin game threads to performance cores (P-cores)",
                optimization_type=OptimizationType.SYSTEM,
                risk_level=RiskLevel.MEDIUM,
                expected_impact=0.5,
                confidence=0.75,
                evidence=[
                    "Intel hybrid architecture detected",
                    "CPU-bound workload benefits from P-core scheduling",
                ],
                implementation_steps=[
                    "Use Process Lasso or similar tool",
                    "Set game affinity to P-cores only (typically cores 0-15)",
                    "Or use start /affinity launch option",
                ],
                rollback_steps=["Reset affinity to all cores"],
                validation_method="Compare 1% lows and average FPS",
                expected_outcome="5-20% improvement in worst-case performance",
            ))

        elif analysis.primary_bottleneck == BottleneckType.VRAM_BOUND:
            self._hypotheses.append(OptimizationHypothesis(
                title="Reduce texture quality",
                description="Lower texture quality to reduce VRAM usage",
                optimization_type=OptimizationType.CONFIG,
                risk_level=RiskLevel.SAFE,
                expected_impact=0.8,
                confidence=0.9,
                evidence=[
                    f"VRAM usage at {analysis.vram_utilization_percent:.1f}%",
                    "VRAM saturation causes severe stuttering",
                ],
                implementation_steps=[
                    "Open graphics settings",
                    "Reduce texture quality by 1-2 levels",
                    "Disable 4K texture packs if installed",
                ],
                validation_method="Monitor VRAM usage in GPU tool",
                expected_outcome="Eliminate VRAM-related stuttering",
            ))

        if analysis.thermal_throttle_detected:
            self._hypotheses.append(OptimizationHypothesis(
                title="Address thermal throttling",
                description="GPU is thermally throttling, reducing performance",
                optimization_type=OptimizationType.HARDWARE,
                risk_level=RiskLevel.MEDIUM,
                expected_impact=0.9,
                confidence=0.95,
                evidence=["GPU temperature exceeded throttle threshold"],
                implementation_steps=[
                    "Improve case airflow",
                    "Clean GPU heatsink and fans",
                    "Increase GPU fan curve in MSI Afterburner",
                    "Consider undervolting GPU",
                ],
                rollback_steps=["Reset fan curve to default"],
                validation_method="Monitor GPU temp and clock speeds",
                expected_outcome="Sustained higher clock speeds, 10-20% FPS gain",
            ))

    def _generate_frame_time_hypotheses(self, analysis: FrameTimeAnalysis):
        """Generate hypotheses from frame time analysis."""

        if analysis.stutter_density > 5:
            self._hypotheses.append(OptimizationHypothesis(
                title="Enable shader pre-caching",
                description="Pre-compile shaders to eliminate compilation stutters",
                optimization_type=OptimizationType.CONFIG,
                risk_level=RiskLevel.SAFE,
                expected_impact=0.6,
                confidence=0.7,
                evidence=[
                    f"High stutter frequency: {analysis.stutter_density:.1f}/min",
                    "Shader compilation is common cause of stutters",
                ],
                implementation_steps=[
                    "Enable Steam shader pre-caching (Steam Settings > Downloads)",
                    "Let shaders download before playing",
                    "Run game for 10+ minutes to populate local cache",
                ],
                validation_method="Compare stutter count after cache warmup",
                expected_outcome="Significant reduction in first-play stutters",
            ))

        if analysis.frame_pacing_score < 70:
            self._hypotheses.append(OptimizationHypothesis(
                title="Optimize frame pacing",
                description="Improve frame delivery consistency",
                optimization_type=OptimizationType.CONFIG,
                risk_level=RiskLevel.SAFE,
                expected_impact=0.5,
                confidence=0.65,
                evidence=[
                    f"Frame pacing score: {analysis.frame_pacing_score:.0f}/100",
                    f"Irregular frames: {analysis.irregular_frames}",
                ],
                implementation_steps=[
                    "Enable VSync or use frame limiter at refresh rate",
                    "Or enable NVIDIA Low Latency Mode",
                    "Try enabling/disabling triple buffering",
                ],
                validation_method="Check frame time graph smoothness",
                expected_outcome="Smoother perceived motion",
            ))

    def _generate_thread_hypotheses(self, analysis: ThreadAnalysis):
        """Generate hypotheses from thread analysis."""

        if analysis.contention_score > 60:
            self._hypotheses.append(OptimizationHypothesis(
                title="Reduce thread contention",
                description="Thread synchronization overhead is high",
                optimization_type=OptimizationType.SYSTEM,
                risk_level=RiskLevel.LOW,
                expected_impact=0.4,
                confidence=0.6,
                evidence=[
                    f"Contention score: {analysis.contention_score:.0f}/100",
                    f"High kernel time threads: {analysis.high_kernel_time_threads}",
                ],
                implementation_steps=[
                    "Close background applications",
                    "Disable unnecessary overlays (Discord, etc.)",
                    "Use Game Mode in Windows",
                ],
                validation_method="Monitor thread behavior after changes",
                expected_outcome="Reduced CPU overhead, smoother frame times",
            ))

        if analysis.main_thread_cpu > 80:
            self._hypotheses.append(OptimizationHypothesis(
                title="Main thread is bottleneck",
                description="Game's main thread is heavily loaded",
                optimization_type=OptimizationType.CONFIG,
                risk_level=RiskLevel.SAFE,
                expected_impact=0.3,
                confidence=0.8,
                evidence=[
                    f"Main thread at {analysis.main_thread_cpu:.1f}% CPU",
                    "Single-threaded bottleneck limits scaling",
                ],
                implementation_steps=[
                    "Reduce game complexity settings (if available)",
                    "Lower AI/physics simulation quality",
                    "Reduce draw distance or object count",
                ],
                validation_method="Monitor main thread CPU usage",
                expected_outcome="Better frame time consistency",
            ))

    def _generate_engine_hypotheses(
        self,
        engine: EngineInfo,
        bottleneck: Optional[BottleneckAnalysis],
    ):
        """Generate engine-specific hypotheses."""

        if engine.name == "Unity":
            self._hypotheses.append(OptimizationHypothesis(
                title="Force DirectX 12 mode",
                description="Unity games often perform better with DX12",
                optimization_type=OptimizationType.LAUNCH_ARG,
                risk_level=RiskLevel.LOW,
                expected_impact=0.4,
                confidence=0.6 if engine.supports_dx12 else 0.3,
                evidence=[
                    "Unity engine detected",
                    "DX12 can improve CPU overhead",
                ],
                implementation_steps=[
                    "Add -force-d3d12 to Steam launch options",
                    "Or try -force-vulkan for Vulkan mode",
                ],
                rollback_steps=["Remove the launch argument"],
                validation_method="Compare FPS and frame times",
                expected_outcome="5-15% FPS improvement on multi-core CPUs",
            ))

        elif "Unreal" in engine.name:
            self._hypotheses.append(OptimizationHypothesis(
                title="Optimize Unreal Engine settings",
                description="Apply UE-specific config optimizations",
                optimization_type=OptimizationType.CONFIG,
                risk_level=RiskLevel.SAFE,
                expected_impact=0.5,
                confidence=0.7,
                evidence=[
                    f"{engine.name} detected",
                    "UE has many tunable parameters",
                ],
                implementation_steps=[
                    "Create/edit Engine.ini in Saved/Config/Windows/",
                    "Add: r.Streaming.PoolSize=3000 (adjust for VRAM)",
                    "Add: r.OneFrameThreadLag=0 for lower latency",
                ],
                rollback_steps=["Delete or rename the Engine.ini file"],
                validation_method="Compare latency and frame times",
                expected_outcome="Lower input latency, smoother streaming",
            ))

    def _generate_spike_hypotheses(self, analysis: SpikeAnalysis):
        """Generate hypotheses from spike correlation analysis."""

        if SpikeCause.ASSET_STREAMING in analysis.spikes_by_cause:
            count = analysis.spikes_by_cause[SpikeCause.ASSET_STREAMING]
            self._hypotheses.append(OptimizationHypothesis(
                title="Optimize asset streaming",
                description="Disk I/O spikes correlate with stutters",
                optimization_type=OptimizationType.CONFIG,
                risk_level=RiskLevel.LOW,
                expected_impact=0.6,
                confidence=0.75,
                evidence=[
                    f"{count} stutters correlated with disk I/O",
                    "Asset streaming from HDD/slow SSD",
                ],
                implementation_steps=[
                    "Move game to fastest SSD",
                    "Increase texture streaming pool size (if configurable)",
                    "Ensure SSD has >10% free space",
                ],
                validation_method="Monitor disk I/O during gameplay",
                expected_outcome="Reduced loading stutters",
            ))

        if SpikeCause.SHADER_COMPILATION in analysis.spikes_by_cause:
            count = analysis.spikes_by_cause[SpikeCause.SHADER_COMPILATION]
            self._hypotheses.append(OptimizationHypothesis(
                title="Pre-compile shaders",
                description="Shader compilation causing stutters",
                optimization_type=OptimizationType.SYSTEM,
                risk_level=RiskLevel.SAFE,
                expected_impact=0.7,
                confidence=0.8,
                evidence=[
                    f"{count} stutters linked to shader compilation",
                    "GPU util drops during these stutters",
                ],
                implementation_steps=[
                    "Delete shader cache and let it rebuild",
                    "Play through all game areas once",
                    "Enable Steam shader pre-caching",
                ],
                validation_method="Monitor for GPU util drops during stutters",
                expected_outcome="Significant stutter reduction after warmup",
            ))

    def _generate_general_hypotheses(self):
        """Generate general optimization suggestions."""

        self._hypotheses.append(OptimizationHypothesis(
            title="Enable Hardware-accelerated GPU scheduling",
            description="Windows 10/11 feature for reduced GPU latency",
            optimization_type=OptimizationType.REGISTRY,
            risk_level=RiskLevel.LOW,
            expected_impact=0.3,
            confidence=0.6,
            evidence=["General optimization for modern GPUs"],
            implementation_steps=[
                "Windows Settings > System > Display > Graphics",
                "Enable Hardware-accelerated GPU scheduling",
                "Restart PC",
            ],
            rollback_steps=["Disable the same setting"],
            validation_method="Compare input latency measurements",
            expected_outcome="1-5ms reduction in input latency",
        ))

        self._hypotheses.append(OptimizationHypothesis(
            title="Disable fullscreen optimizations",
            description="Windows fullscreen optimizations can add latency",
            optimization_type=OptimizationType.SYSTEM,
            risk_level=RiskLevel.SAFE,
            expected_impact=0.2,
            confidence=0.65,
            evidence=["Common source of frame pacing issues"],
            implementation_steps=[
                "Right-click game exe > Properties",
                "Compatibility tab",
                "Check 'Disable fullscreen optimizations'",
            ],
            rollback_steps=["Uncheck the option"],
            validation_method="Compare frame times",
            expected_outcome="More consistent frame delivery",
        ))

    def _generate_summary(self, report: HypothesisReport) -> str:
        """Generate a summary of the optimization report."""
        if not report.hypotheses:
            return "No optimization opportunities identified."

        top = report.hypotheses[0]
        summary_parts = [
            f"Primary bottleneck: {report.primary_bottleneck}",
            f"Top recommendation: {top.title} (confidence: {top.confidence:.0%})",
            f"Total suggestions: {len(report.hypotheses)}",
        ]

        if report.quick_wins:
            summary_parts.append(f"Quick wins: {', '.join(report.quick_wins[:3])}")

        return " | ".join(summary_parts)
