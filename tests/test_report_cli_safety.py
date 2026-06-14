import json
from pathlib import Path

from steam_game_diagnostic.cli import main


def test_cli_generates_read_only_report(tmp_path):
    output = tmp_path / "report.json"
    exit_code = main(["sample-report", "fixtures/samples/frame_session.json", "--output", str(output)])

    assert exit_code == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["schema_version"] == "sgpd-report/v1"
    assert "No Windows, Steam, GPU, process, or game settings modified" in data["legal_compliance"]
    assert data["game"]["name"] == "Example Game"
    assert data["engine_info"]["name"] == "Unity"


def test_cli_generates_review_only_optimizer_contract(tmp_path):
    report = tmp_path / "report.json"
    optimizer = tmp_path / "optimizer.json"

    assert main(["sample-report", "fixtures/samples/frame_session.json", "--output", str(report)]) == 0
    assert main(["optimizer-contract", str(report), "--output", str(optimizer)]) == 0

    data = json.loads(optimizer.read_text(encoding="utf-8"))
    assert data["schema_version"] == "sgpd-optimizer-recommendations/v1"
    assert data["source_schema_version"] == "sgpd-report/v1"
    assert data["mutation_approval"] is False
    assert data["applies_changes"] is False
    assert data["recommendations"]


def test_public_seed_excludes_mutating_optimizer_modules():
    root = Path(__file__).resolve().parents[1]

    assert not (root / "steam_game_diagnostic" / "optimizers" / "registry.py").exists()
    assert not (root / "steam_game_diagnostic" / "optimizers" / "config.py").exists()
    assert not (root / "steam_game_diagnostic" / "optimizers" / "launch_args.py").exists()
    assert not (root / "steam_game_diagnostic" / "optimizers" / "nvidia.py").exists()

    py_files = [path for path in (root / "steam_game_diagnostic").rglob("*.py")]
    combined = "\n".join(path.read_text(encoding="utf-8") for path in py_files)
    forbidden = ["winreg.SetValueEx", "winreg.CreateKeyEx", "set_launch_options", "SetThreadAffinityMask"]
    assert not any(token in combined for token in forbidden)


def test_agent_facing_docs_stay_present_for_future_public_build_out():
    root = Path(__file__).resolve().parents[1]
    required_docs = [
        "docs/AGENT_PROJECT_STATUS.md",
        "docs/INTEGRATION_CONTRACT.md",
        "docs/PUBLIC_RELEASE_CHECKLIST.md",
        "docs/TRUST_BOUNDARIES.md",
        "docs/WINDOWS_OPTIMIZER_FUTURE.md",
        "AGENTS.md",
        "SECURITY.md",
    ]

    missing = [relative for relative in required_docs if not (root / relative).is_file()]

    assert missing == []


def test_integration_contract_defines_downstream_optimizer_boundary():
    root = Path(__file__).resolve().parents[1]
    contract = (root / "docs" / "INTEGRATION_CONTRACT.md").read_text(encoding="utf-8").lower()

    required = [
        "sgpd-report/v1",
        "sgpd-optimizer-recommendations/v1",
        "json sample in and a json diagnostic report out",
        "ranked recommendation contract out",
        "downstream consumer rules",
        "must not treat hypotheses as applied changes",
        "separate owner-approved optimizer package",
        "no raw etw",
        "no optimizer action is applied",
    ]

    for phrase in required:
        assert phrase in contract
