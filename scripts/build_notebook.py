"""Build docs/walkthrough.ipynb from README.md, so the two never disagree.

Markdown and terminal commands (```bash) become markdown cells to copy into a terminal,
as in the Strands workshop notebook: the AgentCore CLI is interactive and runs in a terminal.
The harness memory test (part-1-harness/invoke.py) becomes runnable Python cells.

    python scripts/build_notebook.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "## What do I need before I start?"
END = "## How do I run the tests?"

INTRO = """# Harness in production: walkthrough

Every command of the README, part by part. Run the `bash` blocks in a **terminal** from the repository root
(the AgentCore CLI is interactive and streams progress). The Python cells in part 1 run here.
"""

HARNESS_SETUP = """import sys

sys.path.insert(0, "part-1-harness")
from invoke import ask  # noqa: E402

# Paste the harness ARN from `agentcore status --json` (run it in StoreHarness/).
import os  # noqa: E402

os.environ["HARNESS_ARN"] = "<harness ARN>"
"""


def markdown(text):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": text.strip("\n").splitlines(keepends=True),
    }


def code(text):
    lines = text.strip("\n").splitlines(keepends=True)
    return {
        "cell_type": "code",
        "metadata": {},
        "execution_count": None,
        "outputs": [],
        "source": lines,
    }


def harness_calls(block):
    """Turn `uv run ... part-1-harness/invoke.py <actor> <session> "<prompt>"` lines into ask() calls."""
    joined = block.replace("\\\n", " ")
    calls = re.findall(r'harness/invoke\.py (\S+) (\S+)\s+"([^"]+)"', joined)
    return "\n".join(f"ask({a!r}, {s!r}, {p!r})" for a, s, p in calls)


def build():
    readme = (ROOT / "README.md").read_text()
    body = readme[readme.index(START) : readme.index(END)]
    body = body.replace(
        "](docs/", "]("
    )  # the notebook sits in docs/, next to images/ and prompts.md
    cells = [markdown(INTRO)]
    setup_added = False
    for chunk in re.split(r"(```[a-z]*\n.*?```\n)", body, flags=re.DOTALL):
        if not chunk.strip():
            continue
        if chunk.startswith("```bash") and "part-1-harness/invoke.py" in chunk:
            if not setup_added:
                cells.append(code(HARNESS_SETUP))
                setup_added = True
            cells.append(code(harness_calls(chunk)))
        elif chunk.startswith("```"):
            cells.append(markdown(chunk))
        else:
            for section in re.split(r"\n(?=## )", chunk):
                if section.strip():
                    cells.append(markdown(section))
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            }
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


if __name__ == "__main__":
    out = ROOT / "docs" / "walkthrough.ipynb"
    out.write_text(json.dumps(build(), indent=1) + "\n")
    print(f"wrote {out.name}")
