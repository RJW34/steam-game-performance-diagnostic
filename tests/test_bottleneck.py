from steam_game_diagnostic.analyzers.bottleneck import BottleneckAnalyzer, BottleneckType, ResourceMetrics


def test_gpu_bound_classification():
    metrics = ResourceMetrics(cpu_utilization=[55] * 20, gpu_utilization=[98] * 20)
    result = BottleneckAnalyzer().analyze(metrics)

    assert result.primary_bottleneck == BottleneckType.GPU_BOUND
    assert result.gpu_bound_time_percent == 100


def test_thermal_throttle_overrides_utilization():
    metrics = ResourceMetrics(
        cpu_utilization=[50] * 20,
        gpu_utilization=[50] * 20,
        gpu_temperature=[70, 72, 88],
    )
    result = BottleneckAnalyzer().analyze(metrics)

    assert result.primary_bottleneck == BottleneckType.THERMAL_THROTTLE
    assert result.thermal_throttle_detected is True
