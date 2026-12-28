"""My customer service agent, built with Strands Agents. It runs on a laptop as it is.

python agent.py "Hi, I am customer C-1001. What are my recent orders?"
"""

import sys
from pathlib import Path

from strands import Agent, AgentSkills

from customer_service_tools import get_order_history, lookup_customer, process_refund

HERE = Path(__file__).parent
SYSTEM_PROMPT = (HERE / "system-prompt.md").read_text()


def create_agent(session_manager=None, skills_dir=HERE / "skills"):
    """The store agent: instructions, three tools and the skills in skills_dir."""
    return Agent(
        system_prompt=SYSTEM_PROMPT,
        tools=[lookup_customer, get_order_history, process_refund],
        plugins=[AgentSkills(skills=[str(skills_dir)])],
        session_manager=session_manager,
    )


if __name__ == "__main__":
    create_agent()(sys.argv[1])
