from pathlib import Path

import pytest

from conftest import load_fixture
from readback.adapters.claude_code import to_event
from readback.events import EVENT_TYPES

ROOT = Path("C:\\repo") if Path("C:\\").exists() else Path("/repo")


@pytest.mark.parametrize("name, etype, extra", [
    ("session_start", "session_start", {"detail": "startup"}),
    ("prompt", "prompt", {}),
    ("write_create", "file_create", {"tool": "Write", "lines_added": 4, "lines_removed": 0}),
    ("read", "file_read", {"tool": "Read"}),
    ("edit", "file_edit", {"tool": "Edit", "lines_added": 1, "lines_removed": 1}),
    ("bash_ok", "shell", {"exit_code": 0, "detail": "python hello.py"}),
    ("bash_fail", "shell", {"exit_code": 3}),
    ("bash_rm", "shell", {"exit_code": 0, "detail": "rm seed.txt"}),
    ("read_fail", "error", {"tool": "Read"}),
    ("session_end", "session_end", {}),
])
def test_recorded_payloads_convert(name, etype, extra):
    ev = to_event(load_fixture(name), ROOT)
    assert ev["type"] == etype and ev["type"] in EVENT_TYPES
    for k, v in extra.items():
        assert ev[k] == v, k
    if "duration_ms" in load_fixture(name):
        assert isinstance(ev["duration_ms"], int)


def test_paths_are_relative_to_root():
    if not Path("C:\\").exists():
        pytest.skip("fixture paths are Windows paths")
    assert to_event(load_fixture("edit"), ROOT)["path"] == "hello.py"


def test_stop_is_not_an_event():
    assert to_event(load_fixture("stop"), ROOT) is None


def test_file_contents_never_copied():
    for name in ("write_create", "edit", "read"):
        ev = to_event(load_fixture(name), ROOT)
        assert "greet" not in str(ev)


def test_test_commands_are_test_runs():
    p = load_fixture("bash_ok")
    p["tool_input"]["command"] = "venv/Scripts/python.exe -m pytest -q tests"
    assert to_event(p, ROOT)["type"] == "test_run"


def test_long_detail_is_truncated():
    p = load_fixture("prompt")
    p["prompt"] = "x" * 5000
    assert len(to_event(p, ROOT)["detail"]) < 2100


def test_unknown_tool_skipped():
    p = load_fixture("read")
    p["tool_name"] = "Grep"
    assert to_event(p, ROOT) is None


@pytest.mark.parametrize("cmd, expected", [
    ("pytest -q", True),
    ("cd /r && venv/Scripts/python.exe -m pytest tests", True),
    ("CI=1 npx jest --ci", True),
    ('cat > t.py <<EOF\nx\nEOF\npython -m pytest -q tests', True),
    ("./gradlew test", True),
    ("PY=/v/python.exe; $PY -m pytest -q", True),
    ('"C:/Program Files/Python311/python.exe" -m pytest', True),
    ('python -c "open(\'DEBRIEF.md\').read().replace(\'pytest\', \'\')"', False),
    ("grep -r pytest .", False),
    ("pip install pytest", False),
])
def test_test_command_detection(cmd, expected):
    from readback.adapters.claude_code import is_test
    assert is_test(cmd) is expected
