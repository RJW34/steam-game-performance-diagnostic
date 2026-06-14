import json

from steam_game_diagnostic.cli import main
from steam_game_diagnostic.reporters.optimizer_contract import (
    SCHEMA_VERSION,
    build_optimizer_contract,
)


def _diagnostic_report() -> dict:
    return {
        "schema_version": "sgpd-report/v1",
        "report_id": "sample123",
        "hypothesis_report": {
            "primary_bottleneck": "gpu_bound",
            "quick_wins": ["Reduce render resolution"],
            "hypotheses": [
                {
                    "title": "Set process priority to High",
                    "description": "Increase game process priority for CPU scheduling",
                    "optimization_type": "system",
                    "risk_level": "low",
                    "expected_impact": 0.3,
                    "confidence": 0.7,
                    "priority_score": 0.189,
                    "evidence": ["CPU-bound workload"],
                    "implementation_steps": ["Open Task Manager"],
                    "rollback_steps": ["Set priority back to Normal"],
                    "validation_method": "Monitor frame pacing",
                    "expected_outcome": "Improved consistency",
                },
                {
                    "title": "Reduce render resolution",
                    "description": "Lower internal rendering resolution",
                    "optimization_type": "config",
                    "risk_level": "safe",
                    "expected_impact": 0.7,
                    "confidence": 0.9,
                    "priority_score": 0.63,
                    "evidence": ["GPU-bound workload"],
                    "implementation_steps": ["Open graphics settings"],
                    "rollback_steps": [],
                    "validation_method": "Monitor GPU utilization",
                    "expected_outcome": "Higher average FPS",
                },
            ],
        },
    }


def test_optimizer_contract_is_review_only_and_ranked() -> None:
    payload = build_optimizer_contract(_diagnostic_report())

    assert payload["schema_version"] == SCHEMA_VERSION
    assert payload["source_schema_version"] == "sgpd-report/v1"
    assert payload["mutation_approval"] is False
    assert payload["applies_changes"] is False
    assert payload["requires_separate_owner_approved_optimizer"] is True
    assert payload["summary"]["recommendation_count"] == 2
    assert payload["recommendations"][0]["title"] == "Reduce render resolution"
    assert payload["recommendations"][0]["mutation_approval"] is False
    assert payload["recommendations"][1]["admin_review_required"] is True

    encoded = json.dumps(payload).lower()
    assert "winreg.setvalueex" not in encoded
    assert "setthreadaffinitymask" not in encoded


def test_optimizer_contract_cli_consumes_report_json(tmp_path) -> None:
    report = tmp_path / "report.json"
    output = tmp_path / "optimizer.json"
    report.write_text(json.dumps(_diagnostic_report()), encoding="utf-8")

    exit_code = main(["optimizer-contract", str(report), "--output", str(output), "--limit", "1"])

    assert exit_code == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["schema_version"] == "sgpd-optimizer-recommendations/v1"
    assert data["summary"]["recommendation_count"] == 1
