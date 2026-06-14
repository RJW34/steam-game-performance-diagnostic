"""Review-only optimizer handoff contract.

This module turns an `sgpd-report/v1` diagnostic report into a smaller,
machine-readable recommendation packet for future optimizer tooling. It does
not apply, authorize, or generate mutation commands.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "sgpd-optimizer-recommendations/v1"


def build_optimizer_contract(report: dict[str, Any], *, max_recommendations: int = 10) -> dict[str, Any]:
    """Build a review-only optimizer recommendation contract from report JSON."""
    if max_recommendations < 1:
        raise ValueError("max_recommendations must be at least 1")

    hypotheses = list((report.get("hypothesis_report") or {}).get("hypotheses") or [])
    hypotheses.sort(
        key=lambda item: (
            -float(item.get("priority_score", 0.0) or 0.0),
            str(item.get("title", "")),
        )
    )
    selected = hypotheses[:max_recommendations]

    return {
        "schema_version": SCHEMA_VERSION,
        "producer": "steam-game-performance-diagnostic",
        "source_schema_version": report.get("schema_version"),
        "source_report_id": report.get("report_id"),
        "mutation_approval": False,
        "applies_changes": False,
        "requires_separate_owner_approved_optimizer": True,
        "disallowed_actions": [
            "registry_write",
            "service_change",
            "steam_launch_option_write",
            "game_config_rewrite",
            "process_priority_change",
            "thread_affinity_change",
            "gpu_driver_or_profile_mutation",
        ],
        "summary": {
            "primary_bottleneck": (report.get("hypothesis_report") or {}).get("primary_bottleneck"),
            "recommendation_count": len(selected),
            "quick_wins": list((report.get("hypothesis_report") or {}).get("quick_wins") or []),
        },
        "recommendations": [
            _recommendation_to_contract(item, rank=index)
            for index, item in enumerate(selected, start=1)
        ],
    }


def export_optimizer_contract(
    report: dict[str, Any],
    *,
    max_recommendations: int = 10,
    pretty: bool = True,
) -> str:
    """Serialize the optimizer recommendation contract."""
    payload = build_optimizer_contract(report, max_recommendations=max_recommendations)
    return json.dumps(payload, indent=2 if pretty else None)


def write_optimizer_contract(
    report: dict[str, Any],
    output_path: Path,
    *,
    max_recommendations: int = 10,
) -> dict[str, Any]:
    """Write the optimizer recommendation contract to disk."""
    payload = build_optimizer_contract(report, max_recommendations=max_recommendations)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def _recommendation_to_contract(item: dict[str, Any], *, rank: int) -> dict[str, Any]:
    category = str(item.get("optimization_type", "unknown"))
    risk_level = str(item.get("risk_level", "unknown"))
    return {
        "rank": rank,
        "title": item.get("title", ""),
        "description": item.get("description", ""),
        "category": category,
        "risk_level": risk_level,
        "priority_score": round(float(item.get("priority_score", 0.0) or 0.0), 4),
        "expected_impact": round(float(item.get("expected_impact", 0.0) or 0.0), 4),
        "confidence": round(float(item.get("confidence", 0.0) or 0.0), 4),
        "evidence": list(item.get("evidence") or []),
        "review_only_suggestions": list(item.get("implementation_steps") or []),
        "rollback_notes": list(item.get("rollback_steps") or []),
        "validation_method": item.get("validation_method", ""),
        "expected_outcome": item.get("expected_outcome", ""),
        "requires_owner_review": True,
        "requires_separate_apply_command": True,
        "mutation_approval": False,
        "admin_review_required": _requires_admin_review(category, risk_level),
    }


def _requires_admin_review(category: str, risk_level: str) -> bool:
    if risk_level in {"medium", "high"}:
        return True
    return category in {"registry", "nvidia_profile", "system", "launch_arg"}
