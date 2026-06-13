"""JSON report output."""
import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from .base import DiagnosticReport


class JSONReporter:
    def __init__(self, output_dir: Path = Path("./output")):
        self.output_dir = output_dir

    def generate(self, report: DiagnosticReport) -> str:
        return json.dumps(self._to_dict(report), indent=2, default=self._json_serializer)

    def save(self, report: DiagnosticReport, filename: str | None = None) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        if filename is None:
            filename = f"report_{report.report_id}_{report.generated_at.strftime('%Y%m%d_%H%M%S')}.json"
        output_path = self.output_dir / filename
        output_path.write_text(self.generate(report), encoding="utf-8")
        return output_path

    def load(self, path: Path) -> dict:
        return json.loads(path.read_text(encoding="utf-8"))

    def _to_dict(self, obj: Any) -> Any:
        if is_dataclass(obj) and not isinstance(obj, type):
            return {key: self._to_dict(value) for key, value in asdict(obj).items()}
        if isinstance(obj, list):
            return [self._to_dict(item) for item in obj]
        if isinstance(obj, dict):
            return {str(key): self._to_dict(value) for key, value in obj.items()}
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, Path):
            return str(obj)
        if hasattr(obj, "value"):
            return obj.value
        return obj

    def _json_serializer(self, obj: Any) -> Any:
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, Path):
            return str(obj)
        if hasattr(obj, "value"):
            return obj.value
        if is_dataclass(obj):
            return asdict(obj)
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
