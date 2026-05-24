"""Read and normalize zsh history."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

EXTENDED_PREFIX = re.compile(r"^: (\d+):\d+;(.*)$")

DEFAULT_NOISE_PREFIXES = (
    "ls", "ll", "la", "cd", "pwd", "clear", "exit", "history",
    "claude", "calude", "echo", "which", "man", "open .",
)
DEFAULT_NOISE_EXACT = {"ls", "ll", "la", "cd", "pwd", "clear", "exit"}


@dataclass
class HistoryEntry:
    raw: str
    command: str
    ts: int | None  # unix seconds if EXTENDED_HISTORY is on


def read_history(path: str | Path = "~/.zsh_history") -> list[HistoryEntry]:
    p = Path(path).expanduser()
    if not p.exists():
        return []
    # zsh history may contain bytes that aren't valid UTF-8 (metafied chars).
    text = p.read_text(encoding="utf-8", errors="replace")
    return parse_history_text(text)


def parse_history_text(text: str) -> list[HistoryEntry]:
    """Parse history text (pasted or read from file) into entries."""
    entries: list[HistoryEntry] = []
    buffer = ""
    for line in text.splitlines():
        # Handle multi-line commands continued with trailing backslash.
        if buffer:
            buffer = buffer[:-1] + " " + line  # strip trailing "\" before joining
            if not line.endswith("\\"):
                entries.append(_parse(buffer))
                buffer = ""
            continue
        if line.endswith("\\"):
            buffer = line
            continue
        entries.append(_parse(line))
    if buffer:
        entries.append(_parse(buffer.rstrip("\\")))
    return [e for e in entries if e.command.strip()]


def _parse(line: str) -> HistoryEntry:
    m = EXTENDED_PREFIX.match(line)
    if m:
        return HistoryEntry(raw=line, command=m.group(2).strip(), ts=int(m.group(1)))
    return HistoryEntry(raw=line, command=line.strip(), ts=None)


def filter_entries(
    entries: list[HistoryEntry],
    last_n: int | None = 300,
    exclude_substrings: tuple[str, ...] = (),
    drop_noise: bool = True,
    dedupe_adjacent: bool = True,
    scope_to_last_cd: str | None = None,
) -> list[HistoryEntry]:
    """Apply filters in order: scope -> noise -> excludes -> dedupe -> last_n."""
    out = list(entries)

    if scope_to_last_cd:
        # Find the most recent `cd <scope_to_last_cd>` and keep entries after it
        # up to the next `cd` to a different absolute path.
        scope_norm = os.path.expanduser(scope_to_last_cd).rstrip("/")
        start_idx = None
        for i in range(len(out) - 1, -1, -1):
            cmd = out[i].command.strip()
            if cmd.startswith("cd "):
                target = cmd[3:].strip().strip('"').strip("'")
                target = os.path.expanduser(target).rstrip("/")
                if target == scope_norm or target.endswith(scope_norm):
                    start_idx = i + 1
                    break
        if start_idx is not None:
            out = out[start_idx:]

    if drop_noise:
        out = [
            e for e in out
            if e.command.strip() not in DEFAULT_NOISE_EXACT
            and not any(
                e.command.strip().startswith(p + " ") or e.command.strip() == p
                for p in DEFAULT_NOISE_PREFIXES
            )
        ]

    if exclude_substrings:
        out = [e for e in out if not any(s in e.command for s in exclude_substrings)]

    if dedupe_adjacent:
        deduped: list[HistoryEntry] = []
        for e in out:
            if deduped and deduped[-1].command == e.command:
                continue
            deduped.append(e)
        out = deduped

    if last_n is not None and last_n > 0:
        out = out[-last_n:]

    return out
