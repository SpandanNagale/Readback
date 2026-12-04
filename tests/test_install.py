import json
import subprocess

import pytest

from readback.cli import main


def install(repo, tmp_path):
    return main(["install", "--agent", "claude-code", "--home", str(tmp_path / "home")])


def test_merges_into_existing_settings_once(repo, tmp_path, capsys):
    settings = repo / ".claude" / "settings.local.json"
    settings.parent.mkdir()
    mine = {"permissions": {"allow": ["Bash(ls)"]},
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}}
    settings.write_text(json.dumps(mine))
    assert install(repo, tmp_path) == 0
    s = json.loads(settings.read_text())
    assert s["permissions"] == mine["permissions"]
    stop = [h["command"] for g in s["hooks"]["Stop"] for h in g["hooks"]]
    assert stop[0] == "echo mine" and "-m readback log --agent claude-code" in stop[1]
    assert s["hooks"]["PostToolUse"][0]["matcher"] == "*" and len(s["hooks"]) == 6
    install(repo, tmp_path)  # second run changes nothing
    assert json.loads(settings.read_text()) == s
    assert "already in" in capsys.readouterr().out
    assert (tmp_path / "home" / ".claude" / "skills" / "readback" / "SKILL.md").exists()
    for path in (".readback/x", ".claude/settings.local.json"):  # may already be ignored globally
        assert subprocess.run(["git", "check-ignore", "-q", path], cwd=repo).returncode == 0, path


def test_invalid_settings_left_untouched(repo, tmp_path):
    settings = repo / ".claude" / "settings.local.json"
    settings.parent.mkdir()
    settings.write_text("{not json")
    with pytest.raises(SystemExit, match="Nothing was changed"):
        install(repo, tmp_path)
    assert settings.read_text() == "{not json"
    settings.write_text(json.dumps({"hooks": {"Stop": "oops"}}))
    with pytest.raises(SystemExit, match="Nothing was changed"):
        install(repo, tmp_path)
    assert json.loads(settings.read_text()) == {"hooks": {"Stop": "oops"}}


def test_dry_run_changes_nothing_and_real_run_backs_up(repo, tmp_path, capsys):
    settings = repo / ".claude" / "settings.local.json"
    settings.parent.mkdir()
    settings.write_text('{"model": "x"}')
    main(["install", "--agent", "claude-code", "--dry-run", "--home", str(tmp_path / "home")])
    assert "would add" in capsys.readouterr().out
    assert settings.read_text() == '{"model": "x"}' and not (tmp_path / "home").exists()
    install(repo, tmp_path)
    assert (repo / ".claude" / "settings.local.json.bak").read_text() == '{"model": "x"}'
