"""Bucket shell commands into README-friendly sections."""
from __future__ import annotations

import re
from collections import OrderedDict
from dataclasses import dataclass

from history_reader import HistoryEntry

# Pattern -> bucket. Order matters; first match wins.
RULES: list[tuple[re.Pattern[str], str]] = [
    # Setup / install
    (re.compile(r"^(pip|pip3|pipx|uv)\s+install\b"), "setup"),
    (re.compile(r"^python(3)?\s+-m\s+(pip|venv|virtualenv)\b"), "setup"),
    (re.compile(r"^(brew|port|apt|apt-get|yum|dnf|pacman)\s+(install|add)\b"), "setup"),
    (re.compile(r"^(npm|pnpm|yarn|bun)\s+(install|i|add|ci)\b"), "setup"),
    (re.compile(r"^(gem|cargo|go|composer)\s+install\b"), "setup"),
    (re.compile(r"^poetry\s+(install|add)\b"), "setup"),
    (re.compile(r"^conda\s+(install|create|env)\b"), "setup"),
    (re.compile(r"^curl\b.*\|\s*(sh|bash|zsh)\b"), "setup"),
    (re.compile(r"^\./setup\.sh\b"), "setup"),
    (re.compile(r"^make\s+install\b"), "setup"),
    (re.compile(r"^chmod\s+\+x\b"), "setup"),
    (re.compile(r"^source\s+.*\b(activate|venv|env)\b"), "setup"),

    # Build
    (re.compile(r"^(npm|pnpm|yarn|bun)\s+(run\s+)?build\b"), "build"),
    (re.compile(r"^(cargo|go)\s+build\b"), "build"),
    (re.compile(r"^xcodebuild\b"), "build"),
    (re.compile(r"^docker\s+(build|compose\s+build)\b"), "build"),
    (re.compile(r"^make(\s|$)(?!.*\b(test|install|run|start)\b)"), "build"),
    (re.compile(r"^tsc\b"), "build"),

    # Test
    (re.compile(r"^pytest\b"), "test"),
    (re.compile(r"^python(3)?\s+-m\s+pytest\b"), "test"),
    (re.compile(r"^(npm|pnpm|yarn|bun)\s+(run\s+)?(test|t)\b"), "test"),
    (re.compile(r"^(cargo|go)\s+test\b"), "test"),
    (re.compile(r"^jest\b"), "test"),
    (re.compile(r"^vitest\b"), "test"),
    (re.compile(r"^make\s+test\b"), "test"),

    # Run / start
    (re.compile(r"^\./run\.sh\b"), "run"),
    (re.compile(r"^\./start\.sh\b"), "run"),
    (re.compile(r"^streamlit\s+run\b"), "run"),
    (re.compile(r"^uvicorn\b"), "run"),
    (re.compile(r"^gunicorn\b"), "run"),
    (re.compile(r"^flask\s+run\b"), "run"),
    (re.compile(r"^(npm|pnpm|yarn|bun)\s+(run\s+)?(start|dev|serve)\b"), "run"),
    (re.compile(r"^python(3)?\s+\S*(app|main|server|run)\.py\b"), "run"),
    (re.compile(r"^node\s+\S+"), "run"),
    (re.compile(r"^docker\s+(run|compose\s+up)\b"), "run"),
    (re.compile(r"^make\s+(run|start|dev|serve)\b"), "run"),

    # Git (kept separate, usually excluded from README)
    (re.compile(r"^git\b"), "git"),
    (re.compile(r"^gh\b"), "git"),
]


@dataclass
class Buckets:
    setup: list[str]
    run: list[str]
    build: list[str]
    test: list[str]
    git: list[str]
    misc: list[str]

    def as_dict(self) -> "OrderedDict[str, list[str]]":
        return OrderedDict([
            ("setup", self.setup),
            ("run", self.run),
            ("build", self.build),
            ("test", self.test),
            ("git", self.git),
            ("misc", self.misc),
        ])


def classify(entries: list[HistoryEntry], include_git: bool = False) -> Buckets:
    b = Buckets(setup=[], run=[], build=[], test=[], git=[], misc=[])
    seen: dict[str, set[str]] = {k: set() for k in b.as_dict()}

    for e in entries:
        cmd = e.command.strip()
        bucket = _bucket_for(cmd)
        if bucket == "git" and not include_git:
            # Track in git bucket but it won't be rendered unless caller asks
            pass
        bag = getattr(b, bucket)
        if cmd in seen[bucket]:
            continue
        seen[bucket].add(cmd)
        bag.append(cmd)

    return b


def _bucket_for(cmd: str) -> str:
    for pattern, bucket in RULES:
        if pattern.search(cmd):
            return bucket
    return "misc"
