from steam_game_diagnostic.analyzers.bottleneck import BottleneckAnalyzer, ResourceMetrics
from steam_game_diagnostic.analyzers.engine import EngineDetector
from steam_game_diagnostic.analyzers.frame_time import FrameTimeAnalyzer
from steam_game_diagnostic.analyzers.thread import ThreadAnalyzer, ThreadMetrics
from steam_game_diagnostic.models import ModuleInfo
from steam_game_diagnostic.recommendations import HypothesisGenerator


def test_engine_detector_uses_supplied_modules_only():
    engine = EngineDetector().detect([
        ModuleInfo("UnityPlayer.dll", "C:/Games/UnityPlayer.dll"),
        ModuleInfo("GameAssembly.dll", "C:/Games/GameAssembly.dll"),
        ModuleInfo("d3d12.dll", "C:/Windows/System32/d3d12.dll"),
    ])

    assert engine.name == "Unity"
    assert engine.rendering_api == "DirectX 12"
    assert engine.scripting_runtime == "IL2CPP"


def test_thread_analyzer_is_summary_only():
    analysis = ThreadAnalyzer().summarize([
        ThreadMetrics(thread_id=1, name="MainThread", cpu_percent=88, user_time_ms=200),
        ThreadMetrics(thread_id=2, name="Worker-0", cpu_percent=20, kernel_time_ms=40, user_time_ms=10, state="waiting"),
    ])

    assert analysis.main_thread_id == 1
    assert analysis.worker_threads == 1
    assert analysis.findings


def test_hypothesis_generator_ranks_recommendations():
    frame_time = FrameTimeAnalyzer().analyze([7.0] * 20 + [40.0] + [7.0] * 20)
    bottleneck = BottleneckAnalyzer().analyze(ResourceMetrics(cpu_utilization=[55] * 41, gpu_utilization=[98] * 41))
    report = HypothesisGenerator().generate(bottleneck=bottleneck, frame_time=frame_time)

    assert report.hypotheses
    assert report.quick_wins
    assert "Primary bottleneck" in report.summary
