# Part 3: memory

Part 2 plus AgentCore Memory. Only `main.py` differs: it connects memory by actor ID and session ID, and creates the agent on the first request.

| File | What it is |
|---|---|
| `main.py` | Part 2 plus `connect_memory(actor_id, session_id)` |
| the rest | The same agent code as part 2 |

Steps and commands: [How does my agent remember a customer across sessions?](../README.md#how-does-my-agent-remember-a-customer-across-sessions).

```bash
cd part-3-memory
uv run python agent.py "Hi, I am customer C-1001. What are my recent orders?"   # local, no memory
```
