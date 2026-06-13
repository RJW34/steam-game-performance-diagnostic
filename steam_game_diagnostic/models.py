"""Shared public-safe model types."""
from dataclasses import dataclass


@dataclass
class ModuleInfo:
    """Loaded module metadata supplied by a collector or fixture."""

    name: str
    path: str = ""
    base_address: int = 0
    size: int = 0
