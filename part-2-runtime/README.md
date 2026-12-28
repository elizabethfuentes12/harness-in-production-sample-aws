# Part 2: your own agent on Runtime

A complete customer service agent. It runs on a laptop (`agent.py`) and on AgentCore Runtime (`main.py`).

| File | What it is |
|---|---|
| `agent.py` | `create_agent()`: instructions, three tools, skills |
| `main.py` | `BedrockAgentCoreApp` and the entrypoint; one agent per session |
| `customer_service_tools.py`, `skills/`, `system-prompt.md` | Mock tools, three skills and the instructions |
| `pyproject.toml` | Dependencies |

Steps and commands: [How do I deploy my own agent to AgentCore Runtime?](../README.md#how-do-i-deploy-my-own-agent-to-agentcore-runtime).

```bash
cd part-2-runtime
uv run python agent.py "Hi, I am customer C-1001. What are my recent orders?"
```
