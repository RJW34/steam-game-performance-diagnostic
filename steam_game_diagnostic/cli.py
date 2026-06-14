"""CLI for read-only sample-based diagnostics."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__
from .analyzers import BottleneckAnalyzer, FrameTimeAnalyzer, ResourceMetrics, ThreadAnalyzer, ThreadMetrics
from .analyzers.engine import EngineDetector
from .correlators import SpikeCorrelator
from .models import ModuleInfo
from .recommendations import HypothesisGenerator
from .reporters import JSONReporter, ReportGenerator, write_optimizer_contract


def build_report(sample: dict) -> object:
    target_fps = int(sample.get("target_fps", 144))
    frame_times = [float(value) for value in sample.get("frame_times_ms", [])]
    timestamps = sample.get("timestamps_s") or _timestamps_from_frames(frame_times)

    frame_time = FrameTimeAnalyzer(target_fps=target_fps).analyze(
        frame_times,
        gpu_utilization=sample.get("gpu_utilization"),
        cpu_utilization=sample.get("cpu_utilization"),
    )

    metrics = ResourceMetrics(
        cpu_utilization=list(sample.get("cpu_utilization", [])),
        gpu_utilization=list(sample.get("gpu_utilization", [])),
        vram_used_mb=list(sample.get("vram_used_mb", [])),
        ram_used_mb=list(sample.get("ram_used_mb", [])),
        gpu_temperature=list(sample.get("gpu_temperature", [])),
        gpu_power_percent=list(sample.get("gpu_power_percent", [])),
        disk_read_mb=list(sample.get("io_read_mb", [])),
        disk_write_mb=list(sample.get("io_write_mb", [])),
    )
    bottleneck = BottleneckAnalyzer(
        vram_total_mb=int(sample.get("vram_total_mb", 8192)),
        ram_total_mb=int(sample.get("ram_total_mb", 32768)),
    ).analyze(metrics, frame_times)

    spike = SpikeCorrelator().analyze(
        frame_times=frame_times,
        timestamps=[float(value) for value in timestamps],
        cpu_util=sample.get("cpu_utilization"),
        gpu_util=sample.get("gpu_utilization"),
        io_read=sample.get("io_read_mb"),
        gpu_temp=sample.get("gpu_temperature"),
        gpu_power=sample.get("gpu_power_percent"),
    )

    modules = [
        ModuleInfo(
            name=item.get("name", ""),
            path=item.get("path", ""),
            base_address=int(item.get("base_address", 0)),
            size=int(item.get("size", 0)),
        )
        for item in sample.get("modules", [])
    ]
    engine = EngineDetector().detect(modules=modules)

    thread_metrics = [
        ThreadMetrics(
            thread_id=int(item.get("thread_id", index + 1)),
            name=item.get("name", ""),
            cpu_percent=float(item.get("cpu_percent", 0.0)),
            kernel_time_ms=float(item.get("kernel_time_ms", 0.0)),
            user_time_ms=float(item.get("user_time_ms", 0.0)),
            state=item.get("state", "unknown"),
        )
        for index, item in enumerate(sample.get("threads", []))
    ]
    thread = ThreadAnalyzer().summarize(thread_metrics)

    hypothesis = HypothesisGenerator().generate(
        bottleneck=bottleneck,
        frame_time=frame_time,
        thread=thread,
        engine=engine,
        spike=spike,
    )

    return ReportGenerator(tool_version=__version__).generate(
        system_data=sample.get("system", {}),
        game_data=sample.get("game", {}),
        frame_time=frame_time,
        bottleneck=bottleneck,
        thread=thread,
        spike=spike,
        engine=engine,
        hypothesis=hypothesis,
        collector_results={"sample": sample},
        duration_s=sum(frame_times) / 1000.0 if frame_times else 0.0,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sgpd")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    sample_parser = subparsers.add_parser("sample-report", help="Generate a report from a JSON sample")
    sample_parser.add_argument("sample", type=Path)
    sample_parser.add_argument("--output", "-o", type=Path, default=Path("output/sample-report.json"))

    optimizer_parser = subparsers.add_parser(
        "optimizer-contract",
        help="Write review-only optimizer recommendations from an sgpd report",
    )
    optimizer_parser.add_argument("report", type=Path)
    optimizer_parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("output/optimizer-recommendations.json"),
    )
    optimizer_parser.add_argument("--limit", type=int, default=10)

    args = parser.parse_args(argv)
    if args.command == "sample-report":
        sample = json.loads(args.sample.read_text(encoding="utf-8"))
        report = build_report(sample)
        reporter = JSONReporter(args.output.parent)
        saved = reporter.save(report, args.output.name)
        print(saved)
        return 0
    if args.command == "optimizer-contract":
        report = json.loads(args.report.read_text(encoding="utf-8"))
        write_optimizer_contract(report, args.output, max_recommendations=args.limit)
        print(args.output)
        return 0
    parser.error("unknown command")
    return 2


def _timestamps_from_frames(frame_times: list[float]) -> list[float]:
    timestamps = []
    current = 0.0
    for frame_time in frame_times:
        timestamps.append(current)
        current += frame_time / 1000.0
    return timestamps


if __name__ == "__main__":
    raise SystemExit(main())
