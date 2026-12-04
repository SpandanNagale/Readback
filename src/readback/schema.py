"""Record shapes for decisions.jsonl and notes.jsonl (version 1). Events live in events.py."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional

from .events import EVENT_TYPES, V, now  # noqa: F401 - re-exported

CONFIDENCE = ("high", "medium", "low")
REVERSIBLE = ("easy", "moderate", "hard")
LOGGED = ("live", "reconstructed")
NOTE_TAGS = ("assumption", "deferred", "question", "risk")


@dataclass
class Option:
    name: str
    tradeoff: str


@dataclass
class Decision:
    title: str
    context: str
    options: list
    choice: str
    reason: str
    confidence: str
    reversible: str
    files: list = field(default_factory=list)
    logged: str = "live"
    supersedes: Optional[str] = None
    id: str = ""
    session: str = ""
    ts: str = field(default_factory=now)
    v: int = V

    def __post_init__(self):
        self.options = [o if isinstance(o, Option) else Option(**o) for o in self.options]
        if len(self.options) < 2:
            raise ValueError("a decision needs at least two options, including the one chosen")
        if self.choice not in [o.name for o in self.options]:
            names = ", ".join(repr(o.name) for o in self.options)
            raise ValueError(f"choice {self.choice!r} must equal one option name: {names}")
        for name, value, allowed in (("confidence", self.confidence, CONFIDENCE),
                                     ("reversible", self.reversible, REVERSIBLE),
                                     ("logged", self.logged, LOGGED)):
            if value not in allowed:
                raise ValueError(f"{name} must be one of {', '.join(allowed)}")
        for name in ("title", "context", "reason"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is empty")

    def to_dict(self) -> dict:
        d = asdict(self)
        if d["supersedes"] is None:
            del d["supersedes"]
        return d


@dataclass
class Note:
    tag: str
    text: str
    files: list = field(default_factory=list)
    session: str = ""
    ts: str = field(default_factory=now)
    v: int = V

    def __post_init__(self):
        if self.tag not in NOTE_TAGS:
            raise ValueError(f"tag must be one of {', '.join(NOTE_TAGS)}")

    def to_dict(self) -> dict:
        return asdict(self)
