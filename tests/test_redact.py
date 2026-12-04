import pytest

from conftest import fake_secrets
from readback.redact import redact, redact_obj

SECRETS = fake_secrets()


@pytest.mark.parametrize("kind", sorted(k for k in SECRETS if k != "hex_api_key"))
def test_bare_secret_is_caught(kind):
    text = f"use {SECRETS[kind]} here"
    out, changed = redact(text)
    assert changed and SECRETS[kind] not in out


@pytest.mark.parametrize("line", [
    'API_KEY={k}', 'export STRIPE_SECRET="{k}"', '"key": "{k}"', "password: {k}",
    'DB_PASSWORD = {k}', 'auth_token={k}',
])
def test_secret_assignment_keeps_name(line):
    k = SECRETS["hex_api_key"]
    out, changed = redact(line.format(k=k))
    assert changed and k not in out
    assert "REDACTED" in out


def test_private_key_block():
    block = "-----BEGIN RSA PRIVATE KEY-----\nMIIEow" + "A" * 200 + "\n-----END RSA PRIVATE KEY-----"
    out, changed = redact(f"before\n{block}\nafter")
    assert changed and "MIIEow" not in out and "before" in out and "after" in out


def test_url_credentials():
    out, changed = redact("postgres://admin:hunter2pass@db.local:5432/app")
    assert changed and "hunter2pass" not in out and "db.local" in out


@pytest.mark.parametrize("text", [
    "git checkout 278552c4f0a1b2c3d4e5f60718293a4b5c6d7e8f -- src/app.py",
    "src/readback/adapters/claude_code.py",
    "C:\\Users\\dev\\OneDrive\\Desktop\\project\\pipeline_templates.py",
    "Use OrdinalEncoder with handle_unknown so unseen categories map to -1",
    "the STRIPE_KEY env var",
    "session rb-20261203-1945-k3f and tool_use_id toolu_01ABC",
    "550e8400-e29b-41d4-a716-446655440000",
    "pytest -q tests/test_template_inference.py::test_predicts_on_raw_rows",
    "inference_pipeline.joblib trained_model.joblib TEMPLATE_CLASSIFICATION",
])
def test_no_false_positive(text):
    assert redact(text) == (text, False)


def test_redact_obj_nested():
    obj = {"a": [SECRETS["github"], {"b": "fine"}], "n": 3}
    out, changed = redact_obj(obj)
    assert changed and SECRETS["github"] not in str(out) and out["a"][1]["b"] == "fine" and out["n"] == 3
