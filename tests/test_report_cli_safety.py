import json
from pathlib import Path

from steam_game_diagnostic.cli import main


def test_cli_generates_read_only_report(tmp_path):
    output = tmp_path / "report.json"
    exit_code = main(["sample-report", "fixtures/samples/frame_session.json", "--output", str(output)])

    assert exit_code == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    assert "No Windows, Steam, GPU, process, or game settings modified" in data["legal_compliance"]
    assert data["game"]["name"] == "Example Game"
    assert data["engine_info"]["name"] == "Unity"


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
    ]

    missing = [relative for relative in required_docs if not (root / relative).is_file()]

    assert missing == []
