import re
import time

from readback.cli import main
from readback.events import event
from readback.report import build
from readback.store import PLACEHOLDER, Store


def headings(text):
    return [int(n) for n in re.findall(r"^## (\d+)\. ", text, re.M)]


def session_with_work(repo, *extra_start):
    (repo / "dirty.txt").write_text("before\n")  # modified before the session: must be excluded
    main(["start", "--task", "add greeting", "--model", "m1", *extra_start])
    (repo / "seed.txt").write_text("x\ny\n")
    (repo / "hello.py").write_text("def greet():\n    return 'hi'\n")
    store = Store(repo)
    sid = store.current()
    store.append_event(sid, event("file_create", tool="Write", path="hello.py", lines_added=2, lines_removed=0))
    store.append_event(sid, event("test_run", tool="Bash", detail="python -m pytest -q", exit_code=1))
    store.append_event(sid, event("test_run", tool="Bash", exit_code=0,
                                  detail='cd "/x y" && cat >> t.py <<EOF\nx\nEOF\npython -m pytest -q'))
    main(["decide", "--title", "Return a string", "--context", "caller prints it",
          "--option", "Return str: caller decides output", "--option", "Print inside: simpler, untestable",
          "--choice", "Return str", "--reason", "testable", "--confidence", "high", "--reversible", "easy",
          "--file", "hello.py"])
    main(["note", "risk", "no input validation", "--file", "hello.py"])
    main(["note", "deferred", "i18n of the greeting"])
    return store, sid


def test_report_fills_facts_and_leaves_prose(repo, capsys):
    store, sid = session_with_work(repo)
    assert main(["report"]) == 0
    d = store.session_dir(sid)
    text = (d / "DEBRIEF.md").read_text(encoding="utf-8")
    assert headings(text) == list(range(1, 13))
    assert "| `hello.py` | A | +2 −0 |" in text and text.count("| D-001 |") == 1
    assert "| `seed.txt` | M | +1 −0 |" in text and "none logged" in text
    assert "\n| `dirty.txt` |" not in text and "`dirty.txt`" in text  # excluded from the map, listed in facts
    assert "### D-001 · Return a string (live)" in text
    assert "  - Print inside: Estimate: " + PLACEHOLDER in text
    assert "`python -m pytest -q`: exit 0 (×2)" in text
    assert "no input validation" in text and "i18n of the greeting" in text
    assert "rm hello.py" in text and ".gitignore" not in text and "git checkout " in text and "-- seed.txt" in text
    assert text.count(PLACEHOLDER) > 10
    tl = (d / "timeline.md").read_text(encoding="utf-8")
    assert "**D-001** decided: Return a string → Return str (live)" in tl
    assert "create `hello.py` +2 −0" in tl and "test `python -m pytest -q` → exit 1" in tl


def test_quick_depth_and_existing_debrief_kept(repo, capsys):
    store, sid = session_with_work(repo)
    main(["report", "--depth", "quick"])
    db = store.session_dir(sid) / "DEBRIEF.md"
    assert headings(db.read_text(encoding="utf-8")) == [1, 2, 3, 8, 10]
    db.write_text("written by the agent\n")
    main(["report"])
    assert db.read_text() == "written by the agent\n"
    main(["report", "--force"])
    assert headings(db.read_text(encoding="utf-8")) == list(range(1, 13))


def test_without_git_files_come_from_events(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    main(["start", "--task", "no git"])
    store = Store(tmp_path)
    sid = store.current()
    store.append_event(sid, event("file_edit", tool="Edit", path="a.py", lines_added=3, lines_removed=1))
    main(["report"])
    text = (store.session_dir(sid) / "DEBRIEF.md").read_text(encoding="utf-8")
    assert "| `a.py` | M | +3 −1 |" in text and "from hook events; git unavailable" in text


def test_stop_reminds_while_placeholders_remain(repo, capsys):
    import io, json, sys
    store, sid = session_with_work(repo)
    main(["report"])
    capsys.readouterr()
    payload = {"hook_event_name": "Stop", "cwd": str(repo), "stop_hook_active": False}
    sys.stdin = io.TextIOWrapper(io.BytesIO(json.dumps(payload).encode()))
    main(["log"])
    assert json.loads(capsys.readouterr().out)["decision"] == "block"


def test_fifty_file_session_under_two_seconds(repo, capsys):
    main(["start", "--task", "big"])
    store = Store(repo)
    sid = store.current()
    for i in range(50):
        (repo / f"m{i}.py").write_text("x = 1\n" * i)
        for _ in range(10):
            store.append_event(sid, event("file_edit", tool="Edit", path=f"m{i}.py", lines_added=1, lines_removed=0))
    t = time.perf_counter()
    build(store, sid)
    assert time.perf_counter() - t < 2
    assert (store.session_dir(sid) / "DEBRIEF.md").read_text(encoding="utf-8").count("| A |") == 50
