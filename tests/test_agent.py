"""The local agent: tools, instructions and skills, without a model call."""

import agent as agent_module
from customer_service_tools import get_order_history, lookup_customer, process_refund
from strands import Agent, AgentSkills

SKILLS = ["account-troubleshooting", "order-tracking", "refund-processing"]


def test_tools_return_the_demo_customers_and_orders():
    assert "Sarah Johnson" in lookup_customer("C-1001")
    assert "Mike Chen" in lookup_customer("C-1002")
    assert "[Shipped]" in get_order_history("C-1001")
    assert "[Delayed]" in get_order_history("C-1002")
    assert process_refund("ORD-5521", 79.99).startswith(
        "Refund of $79.99 processed for order ORD-5521"
    )


def _loaded_skills(monkeypatch, **kwargs):
    plugins = []

    class RecordingAgentSkills(AgentSkills):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            plugins.append(self)

    monkeypatch.setattr(agent_module, "AgentSkills", RecordingAgentSkills)
    agent = agent_module.create_agent(**kwargs)
    return agent, sorted(s.name for s in plugins[0].get_available_skills(agent))


def test_the_agent_has_instructions_tools_and_skills(monkeypatch):
    agent, skills = _loaded_skills(monkeypatch)
    assert isinstance(agent, Agent)
    assert (
        "customer service agent for an online electronics store" in agent.system_prompt
    )
    # AgentSkills adds the "skills" tool the model uses to activate a skill.
    assert set(agent.tool_names) == {
        "lookup_customer",
        "get_order_history",
        "process_refund",
        "skills",
    }
    assert skills == SKILLS


def test_skills_can_come_from_another_folder(monkeypatch, tmp_path):
    skill = tmp_path / "order-tracking"
    skill.mkdir()
    (skill / "SKILL.md").write_text(
        "---\nname: order-tracking\ndescription: Track an order.\n---\nSteps.\n"
    )
    _, skills = _loaded_skills(monkeypatch, skills_dir=tmp_path)
    assert skills == ["order-tracking"]


def test_the_agent_uses_the_session_manager_it_gets(monkeypatch):
    seen = {}
    monkeypatch.setattr(agent_module, "Agent", lambda **kwargs: seen.update(kwargs))
    manager = object()
    agent_module.create_agent(session_manager=manager)
    assert seen["session_manager"] is manager
