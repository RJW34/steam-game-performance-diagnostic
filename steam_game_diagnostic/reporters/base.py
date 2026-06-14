"""Base report generation classes."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from ..analyzers.bottleneck import BottleneckAnalysis
from ..analyzers.engine import EngineInfo
from ..analyzers.frame_time import FrameTimeAnalysis
from ..analyzers.thread import ThreadAnalysis
from ..correlators.spike import SpikeAnalysis
from ..recommendations.hypothesis import HypothesisReport


@dataclass
class SystemSnapshot:
    timestamp: datetime
    os_version: str = "Unknown"
    cpu_name: str = "Unknown"
    cpu_cores: int = 0
    ram_gb: float = 0.0
    gpu_name: str = "Unknown"
    gpu_vram_mb: int = 0
    gpu_driver: str = "Unknown"
    is_admin: bool = False


@dataclass
class GameSnapshot:
    name: str = "Unknown"
    steam_app_id: int = 0
    exe_path: str = ""
    process_pid: int = 0
    engine: str = "Unknown"
    rendering_api: str = "Unknown"
    uptime_seconds: float = 0.0


@dataclass
class PerformanceSummary:
    fps_average: float = 0.0
    fps_1_percent_low: float = 0.0
    fps_01_percent_low: float = 0.0
    fps_min: float = 0.0
    fps_max: float = 0.0
    frame_time_avg_ms: float = 0.0
    frame_time_99th_ms: float = 0.0
    consistency_score: float = 0.0
    stutter_count: int = 0
    stutter_density: float = 0.0
    primary_bottleneck: str = "unknown"
    cpu_bound_percent: float = 0.0
    gpu_bound_percent: float = 0.0


@dataclass
class DiagnosticReport:
    report_id: str
    generated_at: datetime
    diagnostic_duration_s: float
    tool_version: str = "0.1.0"
    schema_version: str = "sgpd-report/v1"
    system: SystemSnapshot | None = None
    game: GameSnapshot | None = None
    performance: PerformanceSummary | None = None
    frame_time_analysis: FrameTimeAnalysis | None = None
    bottleneck_analysis: BottleneckAnalysis | None = None
    thread_analysis: ThreadAnalysis | None = None
    spike_analysis: SpikeAnalysis | None = None
    engine_info: EngineInfo | None = None
    hypothesis_report: HypothesisReport | None = None
    collector_results: dict[str, Any] = field(default_factory=dict)
    legal_compliance: str = "Read-only analysis. No Windows, Steam, GPU, process, or game settings modified."


class ReportGenerator:
    def __init__(self, tool_version: str = "0.1.0"):
        self.tool_version = tool_version

    def generate(
        self,
        system_data: dict,
        game_data: dict,
        frame_time: FrameTimeAnalysis | None = None,
        bottleneck: BottleneckAnalysis | None = None,
        thread: ThreadAnalysis | None = None,
        spike: SpikeAnalysis | None = None,
        engine: EngineInfo | None = None,
        hypothesis: HypothesisReport | None = None,
        collector_results: dict | None = None,
        duration_s: float = 0.0,
    ) -> DiagnosticReport:
        import uuid

        report = DiagnosticReport(
            report_id=str(uuid.uuid4())[:8],
            generated_at=datetime.now(),
            diagnostic_duration_s=duration_s,
            tool_version=self.tool_version,
        )
        if system_data:
            report.system = self._build_system_snapshot(system_data)
        if game_data or engine:
            report.game = self._build_game_snapshot(game_data, engine)
        if frame_time and bottleneck:
            report.performance = self._build_performance_summary(frame_time, bottleneck)
        report.frame_time_analysis = frame_time
        report.bottleneck_analysis = bottleneck
        report.thread_analysis = thread
        report.spike_analysis = spike
        report.engine_info = engine
        report.hypothesis_report = hypothesis
        report.collector_results = collector_results or {}
        return report

    def _build_system_snapshot(self, data: dict) -> SystemSnapshot:
        return SystemSnapshot(
            timestamp=datetime.now(),
            os_version=data.get("os_version", data.get("os", "Unknown")),
            cpu_name=data.get("cpu_name", data.get("cpu", "Unknown")),
            cpu_cores=int(data.get("cpu_cores", 0)),
            ram_gb=float(data.get("ram_gb", 0.0)),
            gpu_name=data.get("gpu_name", "Unknown"),
            gpu_vram_mb=int(data.get("gpu_vram_mb", 0)),
            gpu_driver=data.get("gpu_driver", "Unknown"),
            is_admin=bool(data.get("is_admin", False)),
        )

    def _build_game_snapshot(self, data: dict, engine: EngineInfo | None) -> GameSnapshot:
        return GameSnapshot(
            name=data.get("name", "Unknown"),
            steam_app_id=int(data.get("steam_app_id", 0)),
            exe_path=data.get("exe_path", ""),
            process_pid=int(data.get("process_pid", 0)),
            engine=engine.name if engine else data.get("engine", "Unknown"),
            rendering_api=engine.rendering_api if engine else data.get("rendering_api", "Unknown"),
            uptime_seconds=float(data.get("uptime_seconds", 0.0)),
        )

    def _build_performance_summary(
        self,
        frame_time: FrameTimeAnalysis,
        bottleneck: BottleneckAnalysis,
    ) -> PerformanceSummary:
        return PerformanceSummary(
            fps_average=frame_time.fps_average,
            fps_1_percent_low=frame_time.fps_1_percent_low,
            fps_01_percent_low=frame_time.fps_01_percent_low,
            fps_min=frame_time.fps_min,
            fps_max=frame_time.fps_max,
            frame_time_avg_ms=frame_time.frame_time_average,
            frame_time_99th_ms=frame_time.frame_time_99th,
            consistency_score=frame_time.consistency_score,
            stutter_count=frame_time.stutter_count,
            stutter_density=frame_time.stutter_density,
            primary_bottleneck=bottleneck.primary_bottleneck.value,
            cpu_bound_percent=bottleneck.cpu_bound_time_percent,
            gpu_bound_percent=bottleneck.gpu_bound_time_percent,
        )
