"""Load the agent and each step's main.py the way AgentCore Runtime does, without AWS calls."""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(
    0, str(ROOT / "part-2-runtime")
)  # main.py sits next to agent.py in app/CustomerAgent/


@pytest.fixture(autouse=True)
def aws_env(monkeypatch):
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.delenv("AWS_PROFILE", raising=False)


@pytest.fixture
def load_step():
    """Import part-<name>/main.py as a fresh module."""

    def load(name):
        path = ROOT / f"part-{name}" / "main.py"
        spec = importlib.util.spec_from_file_location(
            f"step_{name.replace('-', '_')}", path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    return load
