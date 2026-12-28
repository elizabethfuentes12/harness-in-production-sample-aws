"""Each step's entrypoint, with a fake agent and a fake memory (no AWS calls)."""

from types import SimpleNamespace

import pytest
from bedrock_agentcore.runtime import BedrockAgentCoreApp, RequestContext

SARAH_SESSION = "sarah-orders-session-000000000000001"


class FakeAgent:
    def __init__(self, **kwargs):
        self.kwargs, self.prompts = kwargs, []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        return f"answer {len(self.prompts)}"


@pytest.fixture
def memory_env(monkeypatch):
    monkeypatch.setenv("MEMORY_CUSTOMERMEMORY_ID", "CustomerMemory-abc1234567")


def _fake_memory(module, monkeypatch):
    created = []

    def manager(config, region_name):
        created.append(SimpleNamespace(config=config, region=region_name))
        return created[-1]

    monkeypatch.setattr(module, "AgentCoreMemorySessionManager", manager)
    return created


def _fake_create_agent(module, monkeypatch):
    built = []

    def create_agent(**kwargs):
        built.append(FakeAgent(**kwargs))
        return built[-1]

    monkeypatch.setattr(module, "create_agent", create_agent)
    return built


@pytest.mark.parametrize("step", ["2-runtime", "3-memory", "4-s3-files"])
def test_every_step_is_an_agentcore_app_with_an_entrypoint(
    load_step, memory_env, monkeypatch, step
):
    monkeypatch.setenv("SKILLS_DIR", "/mnt/s3files/skills")
    module = load_step(step)
    assert isinstance(module.app, BedrockAgentCoreApp)
    assert module.app.handlers["main"] is module.invoke


def test_runtime_step_one_agent_keeps_the_conversation(load_step):
    module = load_step("2-runtime")
    module.agent = FakeAgent()
    assert module.invoke({"prompt": "What are my recent orders?"}) == {
        "response": "answer 1"
    }
    assert module.invoke({"prompt": "Which of those is still on its way?"}) == {
        "response": "answer 2"
    }
    assert module.agent.kwargs == {}  # no memory in step 1


def test_memory_step_connects_memory_for_this_customer_and_session(
    load_step, memory_env, monkeypatch
):
    module = load_step("3-memory")
    memories = _fake_memory(module, monkeypatch)
    agents = _fake_create_agent(module, monkeypatch)
    context = RequestContext(session_id=SARAH_SESSION)

    module.invoke({"prompt": "Email me, never phone.", "actor_id": "C-1001"}, context)
    module.invoke({"prompt": "Thanks", "actor_id": "C-1001"}, context)

    assert len(agents) == 1 and agents[0].prompts == [
        "Email me, never phone.",
        "Thanks",
    ]
    (memory,) = memories
    assert agents[0].kwargs == {"session_manager": memory}
    config = memory.config
    assert (config.memory_id, config.actor_id, config.session_id) == (
        "CustomerMemory-abc1234567",
        "C-1001",
        SARAH_SESSION,
    )
    # Default namespaces of the SEMANTIC and USER_PREFERENCE strategies in the AgentCore CLI.
    assert set(config.retrieval_config) == {
        "/users/{actorId}/facts",
        "/users/{actorId}/preferences",
    }
    assert memory.region == "us-east-1"


def test_memory_step_needs_the_customer(load_step, memory_env, monkeypatch):
    module = load_step("3-memory")
    _fake_memory(module, monkeypatch)
    _fake_create_agent(module, monkeypatch)
    with pytest.raises(KeyError):
        module.invoke({"prompt": "Hi"}, RequestContext(session_id=SARAH_SESSION))


def test_s3files_step_reads_skills_from_the_mount(load_step, memory_env, monkeypatch):
    monkeypatch.setenv("SKILLS_DIR", "/mnt/s3files/skills")
    module = load_step("4-s3-files")
    _fake_memory(module, monkeypatch)
    agents = _fake_create_agent(module, monkeypatch)

    module.invoke(
        {"prompt": "Where is my keyboard?", "actor_id": "C-1002"},
        RequestContext(session_id=SARAH_SESSION),
    )

    assert agents[0].kwargs["skills_dir"] == "/mnt/s3files/skills"
    assert "session_manager" in agents[0].kwargs


def test_s3files_step_changes_only_the_skills_folder():
    """Step 3 is step 2 plus the skills_dir argument, so the video can show it as one small diff."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]

    def body(step):
        return (root / f"part-{step}" / "main.py").read_text().split('"""', 2)[2]

    step2 = body("3-memory").replace(
        'agent = create_agent(session_manager=connect_memory(payload["actor_id"], context.session_id))',
        "agent = create_agent(\n"
        '            session_manager=connect_memory(payload["actor_id"], context.session_id),\n'
        '            skills_dir=os.environ["SKILLS_DIR"],  # new in part 4: the S3 Files mount\n'
        "        )",
    )
    assert step2 == body("4-s3-files")
