"""Read-only thread analysis model for public diagnostic reports."""
from dataclasses import dataclass, field


@dataclass
class ThreadMetrics:
    thread_id: int
    name: str = ""
    cpu_percent: float = 0.0
    kernel_time_ms: float = 0.0
    user_time_ms: float = 0.0
    priority: int = 0
    state: str = "unknown"
    wait_reason: str = ""
    affinity_mask: int = 0


@dataclass
class ThreadAnalysis:
    total_threads: int = 0
    active_threads: int = 0
    worker_threads: int = 0
    main_thread_cpu: float = 0.0
    main_thread_id: int = 0
    render_thread_cpu: float = 0.0
    render_thread_id: int = 0
    top_threads: list[ThreadMetrics] = field(default_factory=list)
    contention_score: float = 0.0
    high_kernel_time_threads: int = 0
    threads_waiting: int = 0
    threads_on_p_cores: int = 0
    threads_on_e_cores: int = 0
    affinity_optimized: bool = False
    findings: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


class ThreadAnalyzer:
    """Summarizes supplied thread metrics without mutating process state."""

    def summarize(self, metrics: list[ThreadMetrics]) -> ThreadAnalysis:
        result = ThreadAnalysis(total_threads=len(metrics))
        if not metrics:
            result.findings.append("No thread samples supplied")
            return result

        sorted_metrics = sorted(metrics, key=lambda item: item.cpu_percent, reverse=True)
        result.top_threads = sorted_metrics[:10]
        result.active_threads = sum(1 for item in metrics if item.cpu_percent > 1.0)
        result.worker_threads = sum(1 for item in metrics if "worker" in item.name.lower())
        result.high_kernel_time_threads = sum(
            1 for item in metrics if item.kernel_time_ms > item.user_time_ms
        )
        result.threads_waiting = sum(1 for item in metrics if item.state.lower() == "waiting")

        main_candidates = [item for item in sorted_metrics if "main" in item.name.lower()]
        main = main_candidates[0] if main_candidates else sorted_metrics[0]
        result.main_thread_id = main.thread_id
        result.main_thread_cpu = main.cpu_percent

        render_candidates = [
            item
            for item in sorted_metrics
            if any(token in item.name.lower() for token in ("render", "draw", "gpu", "d3d", "dx"))
        ]
        if render_candidates:
            render = render_candidates[0]
            result.render_thread_id = render.thread_id
            result.render_thread_cpu = render.cpu_percent

        result.contention_score = self._contention_score(metrics)
        self._add_findings(result)
        return result

    def analyze(self, pid: int) -> ThreadAnalysis:
        raise NotImplementedError(
            "Live thread inspection is intentionally not included in the public seed. "
            "Supply captured ThreadMetrics to summarize() instead."
        )

    def _contention_score(self, metrics: list[ThreadMetrics]) -> float:
        if not metrics:
            return 0.0
        total_kernel = sum(item.kernel_time_ms for item in metrics)
        total_user = sum(item.user_time_ms for item in metrics)
        kernel_score = 0.0
        if total_kernel + total_user > 0:
            kernel_score = total_kernel / (total_kernel + total_user) * 40
        waiting_score = sum(1 for item in metrics if item.state.lower() == "waiting") / len(metrics) * 30
        cpu_score = min(30.0, sum(item.cpu_percent for item in metrics if item.cpu_percent > 10) / 10)
        return min(100.0, kernel_score + waiting_score + cpu_score)

    def _add_findings(self, result: ThreadAnalysis) -> None:
        if result.contention_score > 60:
            result.findings.append(f"High thread contention score: {result.contention_score:.0f}/100")
            result.recommendations.append("Inspect blocking background work and overlay activity")
        if result.main_thread_cpu > 80:
            result.findings.append(f"Main thread heavily loaded: {result.main_thread_cpu:.1f}% CPU")
            result.recommendations.append("Reduce CPU-heavy in-game settings or background load")
        if result.high_kernel_time_threads:
            result.findings.append(
                f"{result.high_kernel_time_threads} thread(s) spent more time in kernel mode than user mode"
            )
