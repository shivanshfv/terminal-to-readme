"""Generate README sections. Setup/Commands are deterministic; Architecture uses Claude CLI."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from classifier import Buckets

CLAUDE_CLI_CANDIDATES = ["claude"]

ARCHITECTURE_PROMPT = """\
You are writing the "Architecture Notes" section of a README.md for a project, \
based only on a list of shell commands the developer ran while working on it.

Rules:
- Output 4–10 short bullet points, in plain prose (no headings, no code fences).
- Infer language/runtime, frameworks, package manager, how the app is launched, \
  where data lives, and any obvious external services (docker, cloud CLIs, db tools).
- If a signal is ambiguous, say "likely" rather than asserting.
- Do NOT restate the install/run commands — those live in other sections.
- Do NOT invent files or features that aren't suggested by the commands.
- Skip anything you can't reasonably infer. A short, honest list beats padding.

Commands by category (deduped):

SETUP:
{setup}

RUN:
{run}

BUILD:
{build}

TEST:
{test}

OTHER:
{misc}

Write the Architecture Notes bullets now.
"""


def _claude_path() -> str | None:
    for candidate in CLAUDE_CLI_CANDIDATES:
        if Path(candidate).exists():
            return candidate
        found = shutil.which(candidate)
        if found:
            return found
    return None


def architecture_notes(buckets: Buckets, timeout: int = 120) -> str:
    cli = _claude_path()
    if cli is None:
        return "_Claude CLI not found — skipping architecture notes._"

    def fmt(items: list[str]) -> str:
        return "\n".join(f"- {c}" for c in items) if items else "(none)"

    prompt = ARCHITECTURE_PROMPT.format(
        setup=fmt(buckets.setup),
        run=fmt(buckets.run),
        build=fmt(buckets.build),
        test=fmt(buckets.test),
        misc=fmt(buckets.misc[:30]),  # cap misc noise
    )

    try:
        result = subprocess.run(
            [cli, "-p", prompt],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return "_Claude CLI timed out — skipping architecture notes._"
    except Exception as exc:  # noqa: BLE001
        return f"_Claude CLI error: {exc}_"

    out = (result.stdout or "").strip()
    if not out:
        return f"_Claude CLI returned no output. stderr: {result.stderr.strip()[:300]}_"
    return out


def build_readme(
    project_name: str,
    buckets: Buckets,
    architecture: str,
    include_misc: bool = False,
) -> str:
    lines: list[str] = []
    lines.append(f"# {project_name}")
    lines.append("")
    lines.append("> Draft README generated from shell history. Review before committing.")
    lines.append("")

    lines.append("## Setup")
    lines.append("")
    if buckets.setup:
        lines.append("```bash")
        lines.extend(buckets.setup)
        lines.append("```")
    else:
        lines.append("_No setup commands detected in the captured history._")
    lines.append("")

    lines.append("## Commands")
    lines.append("")
    sub = [
        ("Run", buckets.run),
        ("Build", buckets.build),
        ("Test", buckets.test),
    ]
    rendered = False
    for title, items in sub:
        if not items:
            continue
        rendered = True
        lines.append(f"### {title}")
        lines.append("")
        lines.append("```bash")
        lines.extend(items)
        lines.append("```")
        lines.append("")
    if not rendered:
        lines.append("_No run/build/test commands detected._")
        lines.append("")

    if include_misc and buckets.misc:
        lines.append("### Other")
        lines.append("")
        lines.append("```bash")
        lines.extend(buckets.misc[:40])
        lines.append("```")
        lines.append("")

    lines.append("## Architecture Notes")
    lines.append("")
    lines.append(architecture.strip() or "_No architecture notes generated._")
    lines.append("")

    return "\n".join(lines)
