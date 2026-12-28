# Part 1: managed harness

A product assistant with no agent code: its instructions, its one tool (remote MCP, Exa) and `invoke.py` to test memory with an actor ID.

| File | What it is |
|---|---|
| `system-prompt.md` | The assistant's instructions |
| `tools.json` | The harness tool: a remote MCP server |
| `invoke.py` | `InvokeHarness` with `actorId`, to test memory |

Steps and commands: [How do I run an agent without writing agent code?](../README.md#how-do-i-run-an-agent-without-writing-agent-code).

```bash
cd part-1-harness
uv run --with boto3 python invoke.py <actor-id> <session-id> "<prompt>"   # needs HARNESS_ARN
```
