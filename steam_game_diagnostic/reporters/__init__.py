"""Report generation."""
from .base import (
    DiagnosticReport,
    GameSnapshot,
    PerformanceSummary,
    ReportGenerator,
    SystemSnapshot,
)
from .json_report import JSONReporter
from .optimizer_contract import (
    SCHEMA_VERSION as OPTIMIZER_CONTRACT_SCHEMA_VERSION,
    build_optimizer_contract,
    export_optimizer_contract,
    write_optimizer_contract,
)

__all__ = [
    "DiagnosticReport",
    "GameSnapshot",
    "PerformanceSummary",
    "ReportGenerator",
    "SystemSnapshot",
    "JSONReporter",
    "OPTIMIZER_CONTRACT_SCHEMA_VERSION",
    "build_optimizer_contract",
    "export_optimizer_contract",
    "write_optimizer_contract",
]
