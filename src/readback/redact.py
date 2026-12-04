"""Remove secrets from text before it touches disk. Every write goes through redact_obj."""
from __future__ import annotations

import math
import re
from collections import Counter

# (kind, pattern). Order matters: specific vendor formats first, generic ones last.
PATTERNS = [
    ("private_key", re.compile(
        r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)", re.S)),
    ("jwt", re.compile(r"\beyJ[\w-]{8,}\.eyJ[\w-]{8,}\.[\w-]{8,}")),
    ("anthropic_openai", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("stripe", re.compile(r"\b[srp]k_(?:live|test)_[A-Za-z0-9]{16,}")),
    ("github", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})")),
    ("gitlab", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("slack", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("google", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("huggingface", re.compile(r"\bhf_[A-Za-z0-9]{30,}")),
    ("npm", re.compile(r"\bnpm_[A-Za-z0-9]{36}")),
    ("url_credentials", re.compile(r"(?<=://)[^/\s:@]+:[^/\s@]+(?=@)")),
]

# NAME=value, NAME: value, "name": "value" where the name looks secret.
# Keeps the name, replaces only the value.
ASSIGNMENT = re.compile(
    r"""(?ix)
    (["']?[A-Z0-9_.-]*(?:secret|token|passw(?:or)?d|pwd|api[_-]?key|access[_-]?key|private[_-]?key
        |credential|auth|\bkey)[A-Z0-9_.-]*["']?)   # name
    (\s*[:=]\s*)                                      # separator
    (["']?)([^\s"',;}{]{6,})(["']?)                   # value
    """)

TOKEN = re.compile(r"[A-Za-z0-9+_=-]{24,}")
ENTROPY_BITS = 4.2  # hex (git SHAs) tops out at 4.0, so it never trips this


def _entropy(s: str) -> float:
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


def _high_entropy(m: re.Match) -> str:
    s = m.group(0)
    if (any(c.isdigit() for c in s) and any(c.isalpha() for c in s)
            and _entropy(s) > ENTROPY_BITS):
        return "[REDACTED:high_entropy]"
    return s


def redact(text: str) -> tuple[str, bool]:
    """Return (clean_text, changed)."""
    out = text
    for kind, pat in PATTERNS:
        out = pat.sub(f"[REDACTED:{kind}]", out)
    out = ASSIGNMENT.sub(
        lambda m: m.group(0) if m.group(4).startswith("[REDACTED")
        else f"{m.group(1)}{m.group(2)}{m.group(3)}[REDACTED:assignment]{m.group(5)}", out)
    out = TOKEN.sub(_high_entropy, out)
    return out, out != text


def redact_obj(obj):
    """Redact every string inside dicts/lists. Returns (clean_obj, changed)."""
    if isinstance(obj, str):
        return redact(obj)
    if isinstance(obj, list):
        pairs = [redact_obj(v) for v in obj]
        return [p[0] for p in pairs], any(p[1] for p in pairs)
    if isinstance(obj, dict):
        changed = False
        out = {}
        for k, v in obj.items():
            out[k], c = redact_obj(v)
            changed |= c
        return out, changed
    return obj, False
