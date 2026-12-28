"""part-1-harness/invoke.py sends the actor ID and session ID, and prints the streamed text."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "harness_invoke", ROOT / "part-1-harness" / "invoke.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_sends_actor_and_session_and_prints_the_answer(monkeypatch, capsys):
    module = _load()
    calls = {}

    class FakeClient:
        def invoke_harness(self, **kwargs):
            calls.update(kwargs)
            return {
                "stream": [
                    {"contentBlockDelta": {"delta": {"text": "A MacBook Air "}}},
                    {"messageStop": {}},
                    {"contentBlockDelta": {"delta": {"text": "hub."}}},
                ]
            }

    monkeypatch.setenv(
        "HARNESS_ARN",
        "arn:aws:bedrock-agentcore:us-east-1:111111111111:harness/store-abcdefghij",
    )
    monkeypatch.setattr(module.boto3, "client", lambda service, **kwargs: FakeClient())

    module.ask(
        "sarah", "sarah-hub-session-00000000000000001", "Which USB-C hub should I buy?"
    )

    assert calls["actorId"] == "sarah"
    assert calls["runtimeSessionId"] == "sarah-hub-session-00000000000000001"
    assert calls["messages"] == [
        {"role": "user", "content": [{"text": "Which USB-C hub should I buy?"}]}
    ]
    assert capsys.readouterr().out == "A MacBook Air hub.\n"


def test_readme_session_ids_are_long_enough():
    import re

    readme = (ROOT / "README.md").read_text()
    ids = re.findall(r"(?:--session-id |invoke\.py \w+ )([a-z][\w-]+)", readme)
    assert ids and all(len(i) >= 33 for i in ids), [i for i in ids if len(i) < 33]
