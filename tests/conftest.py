import json
import random
import string
import subprocess
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures" / "claude_code"
rng = random.Random(7)


def _r(n, chars=string.ascii_letters + string.digits):
    return "".join(rng.choice(chars) for _ in range(n))


def fake_secrets() -> dict:
    """Planted fake keys, built at runtime so no key-shaped string is committed."""
    up = string.ascii_uppercase + string.digits
    return {
        "anthropic": "sk-" + "ant-api03-" + _r(40),
        "openai": "sk-" + "proj-" + _r(40),
        "github": "gh" + "p_" + _r(36),
        "github_pat": "github" + "_pat_" + _r(60, string.ascii_letters + string.digits + "_"),
        "aws": "AK" + "IA" + _r(16, up),
        "slack": "xo" + "xb-" + _r(12, string.digits) + "-" + _r(24),
        "google": "AI" + "za" + _r(35),
        "stripe": "sk" + "_live_" + _r(24),
        "hf": "h" + "f_" + _r(34),
        "jwt": "ey" + "J" + _r(20) + ".ey" + "J" + _r(30) + "." + _r(43),
        "random_token": _r(40),
        "hex_api_key": _r(32, "0123456789abcdef"),  # kaggle-style, only caught by name
    }


def load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture
def repo(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "seed.txt").write_text("x\n")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "seed"],
                   cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def all_text_under(path: Path) -> str:
    return "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in path.rglob("*") if p.is_file())
