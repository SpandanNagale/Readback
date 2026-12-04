import io
import json
import sys

import pytest

from conftest import all_text_under, fake_secrets, load_fixture
from readback.cli import main
from readback.store import Store


def run_hook(payload: dict, monkeypatch, capsys) -> str:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(payload).encode())))
    assert main(["log", "--agent", "claude-code"]) == 0
    return capsys.readouterr().out


def hook_payload(name, repo, **changes):
    p = load_fixture(name)
    p["cwd"] = str(repo)
    if "file_path" in p.get("tool_input", {}):
        p["tool_input"]["file_path"] = str(repo / "hello.py")
    p.update(changes)
    return p


def decide(*extra):
    return main(["decide", "--title", "Bundle preprocessing in a Pipeline",
                 "--context", "Templates refit encoders inline",
                 "--option", "sklearn Pipeline: one artifact, needs ColumnTransformer",
                 "--option", "Dict of fitted parts: flexible, caller must reassemble",
                 "--choice", "sklearn Pipeline", "--reason", "Callers get one predict()",
                 "--confidence", "high", "--reversible", "easy", "--file", "pipeline_templates.py", *extra])


def test_start_creates_session_and_gitignore(repo, capsys):
    assert main(["start", "--task", "add inference path", "--model", "m1"]) == 0
    store = Store(repo)
    sid = store.current()
    meta = store.meta(sid)
    assert meta["task"] == "add inference path" and meta["base_commit"] and meta["already_dirty"] == []
    assert ".readback/" in (repo / ".gitignore").read_text()
    assert capsys.readouterr().out.strip().endswith(sid)


def test_decide_assigns_ids_and_validates(repo, capsys):
    main(["start", "--task", "t"])
    capsys.readouterr()
    assert decide() == 0 and decide("--supersedes", "D-001") == 0
    assert capsys.readouterr().out.split() == ["D-001", "D-002"]
    store = Store(repo)
    recs = store.read(store.current(), "decisions.jsonl")
    assert [r["logged"] for r in recs] == ["live", "live"] and recs[1]["supersedes"] == "D-001"
    assert recs[0]["options"][0] == {"name": "sklearn Pipeline", "tradeoff": "one artifact, needs ColumnTransformer"}
    with pytest.raises(SystemExit):
        main(["decide", "--title", "x", "--context", "c", "--option", "A: a", "--choice", "A",
              "--reason", "r", "--confidence", "high", "--reversible", "easy"])  # one option only


def test_choice_may_be_full_option_text(repo, capsys):
    main(["start", "--task", "t"])
    assert main(["decide", "--title", "t", "--context", "c", "--option", "TTL dict: a few lines",
                 "--option", "lru_cache: no TTL", "--choice", "TTL dict: a few lines", "--reason", "r",
                 "--confidence", "high", "--reversible", "easy"]) == 0
    store = Store(repo)
    assert store.read(store.current(), "decisions.jsonl")[0]["choice"] == "TTL dict"


def test_reconstructed_label(repo, capsys):
    main(["start", "--task", "t"])
    decide("--reconstructed")
    store = Store(repo)
    assert store.read(store.current(), "decisions.jsonl")[0]["logged"] == "reconstructed"


def test_note(repo):
    main(["start", "--task", "t"])
    assert main(["note", "risk", "Allowlist matched by prefix", "--file", "src/auth.py"]) == 0
    store = Store(repo)
    n = store.read(store.current(), "notes.jsonl")[0]
    assert n["tag"] == "risk" and n["files"] == ["src/auth.py"]


def test_decide_without_session_fails(repo):
    with pytest.raises(SystemExit):
        decide()


def test_session_start_nudges_skill(repo, monkeypatch, capsys):
    out = run_hook(hook_payload("session_start", repo), monkeypatch, capsys)
    assert "readback skill" in out
    assert run_hook(hook_payload("prompt", repo), monkeypatch, capsys) == ""  # other hooks stay silent


def test_hook_session_is_claimed_by_start(repo, monkeypatch, capsys):
    run_hook(hook_payload("session_start", repo), monkeypatch, capsys)
    hook_sid = Store(repo).current()
    main(["start", "--task", "t"])
    assert Store(repo).current() == hook_sid  # claimed, not a second session
    main(["start", "--task", "second task"])
    assert Store(repo).current() != hook_sid  # already claimed: new session


def test_full_hook_sequence(repo, monkeypatch, capsys):
    for name in ("session_start", "prompt", "write_create", "read", "edit", "bash_ok", "bash_fail", "read_fail"):
        run_hook(hook_payload(name, repo), monkeypatch, capsys)
    store = Store(repo)
    events = store.read(store.current(), "events.jsonl")
    assert [e["type"] for e in events] == ["session_start", "prompt", "file_create", "file_read",
                                           "file_edit", "shell", "shell", "error"]
    assert [e["seq"] for e in events] == list(range(1, 9))
    assert events[2]["path"] == "hello.py"


def test_stop_reminds_once_when_edits_and_no_debrief(repo, monkeypatch, capsys):
    run_hook(hook_payload("session_start", repo), monkeypatch, capsys)
    assert run_hook(hook_payload("stop", repo), monkeypatch, capsys) == ""  # no edits yet
    run_hook(hook_payload("edit", repo), monkeypatch, capsys)
    out = run_hook(hook_payload("stop", repo), monkeypatch, capsys)
    assert json.loads(out)["decision"] == "block"
    assert run_hook(hook_payload("stop", repo), monkeypatch, capsys) == ""  # only once


def test_hook_never_raises_on_garbage(repo, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"not json")))
    assert main(["log"]) == 0
    assert capsys.readouterr().out == ""
    assert (repo / ".readback" / "errors.log").exists()


def test_planted_secrets_never_reach_disk(repo, monkeypatch, capsys):
    """Plan check: no planted fake key reaches disk through any write path."""
    secrets = fake_secrets()
    # A bare 32-char hex key looks like an MD5 hash; it is only caught next to a secret-like name.
    blob = " ".join(v for k, v in secrets.items() if k != "hex_api_key")
    env_line = f"API_KEY={secrets['hex_api_key']}"
    run_hook(hook_payload("session_start", repo), monkeypatch, capsys)
    run_hook(hook_payload("prompt", repo, prompt=f"use these: {blob} {env_line}"), monkeypatch, capsys)
    bash = hook_payload("bash_ok", repo)
    bash["tool_input"]["command"] = f"curl -H 'Authorization: Bearer {secrets['openai']}' {env_line}"
    run_hook(bash, monkeypatch, capsys)
    fail = hook_payload("bash_fail", repo, error=f"Exit code 1\n{blob}")
    run_hook(fail, monkeypatch, capsys)
    main(["start", "--task", f"rotate {secrets['aws']}"])
    main(["decide", "--title", f"Store {secrets['stripe']}", "--context", blob,
          "--option", f"Env var: {env_line}", "--option", f"Inline: {secrets['github']}",
          "--choice", "Env var", "--reason", f"password: {secrets['hex_api_key']}",
          "--confidence", "low", "--reversible", "hard"])
    main(["note", "risk", blob])
    main(["report"])
    on_disk = all_text_under(repo / ".readback")
    leaked = [k for k, v in secrets.items() if v in on_disk]
    assert leaked == []
    store = Store(repo)
    assert any(e["redacted"] for e in store.read(store.current(), "events.jsonl"))
