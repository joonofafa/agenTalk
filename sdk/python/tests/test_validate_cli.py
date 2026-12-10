import json
import subprocess
import sys
from pathlib import Path

import pytest

from agentalk.validate import main

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = sorted((ROOT / "examples").glob("*.json"))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_cli_ok(path, capsys):
    assert main([str(path)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("OK")


def test_cli_invalid(tmp_path, capsys):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"version": "1.0"}), encoding="utf-8")
    assert main([str(path)]) == 1
    out = capsys.readouterr().out
    assert out.startswith("INVALID")
    assert "message-id" in out


def test_cli_not_json(tmp_path, capsys):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    assert main([str(path)]) == 1
    assert "not valid JSON" in capsys.readouterr().out


def test_cli_missing_file(capsys):
    assert main(["/nonexistent/message.json"]) == 1
    assert "cannot read" in capsys.readouterr().out


def test_python_m_entry_point():
    result = subprocess.run(
        [sys.executable, "-m", "agentalk.validate", str(EXAMPLES[0])],
        cwd=str(ROOT / "sdk" / "python"),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("OK")
