# Use a coding assistant for parts 2 to 4

Parts 2 to 4 of the walkthrough can be run by a coding assistant. The video uses Kiro with the [Agent Toolkit for AWS](https://aws.amazon.com/products/developer-tools/agent-toolkit-for-aws), which gives a coding agent "the tools, knowledge, and guardrails to build production-ready infrastructure on AWS" and fetches current AWS documentation, so it knows services newer than its training data, such as Amazon Bedrock AgentCore.

## Install the Agent Toolkit for AWS in Kiro

Prerequisites: [uv](https://docs.astral.sh/uv/) and AWS credentials. Add the AWS MCP Server to `~/.kiro/settings/mcp.json` (from the [official getting started](https://aws.amazon.com/products/developer-tools/agent-toolkit-for-aws); check it for the current proxy version):

```json
{
  "mcpServers": {
    "aws-mcp": {
      "command": "uvx",
      "timeout": 100000,
      "transport": "stdio",
      "args": [
        "mcp-proxy-for-aws@1.6.3",
        "https://aws-mcp.us-east-1.api.aws/mcp",
        "--metadata", "AWS_REGION=us-east-1"
      ]
    }
  }
}
```

Then install the skills:

```bash
npx skills add aws/agent-toolkit-for-aws/skills
```

In Claude Code, install the plugin instead: `/plugin install aws-agents@claude-plugins-official` (skills for building AI agents with Amazon Bedrock and AgentCore). See the [Agent Toolkit for AWS repository](https://github.com/aws/agent-toolkit-for-aws) for other assistants.

## What to ask

Ask for the result; the assistant runs the AgentCore CLI commands of the [README](README.md). Review every command before you approve it: `agentcore deploy` and `aws cloudformation deploy` create resources in your account. The code in `steps/` is the reference result.

| Part | Prompt | Reference |
|---|---|---|
| 2 | `Deploy my agent in agent/ to AgentCore Runtime, without memory for now.` (then, if its `main.py` creates the agent inside the entrypoint: `In agent/main.py, create the agent once when the file loads, so each session keeps its conversation. Then redeploy.`) | `steps/2-runtime/main.py` |
| 3 | `Add AgentCore Memory to my agent, so it remembers each customer's facts and preferences across sessions. The customer is the actor.` | `steps/3-memory/main.py` |
| 4 | `Move my agent's skills to S3 Files, with no VPC, using the CloudFormation template in infra/.` | `steps/4-s3-files/main.py`, `infra/runtime-s3files.json` |

Then test each part yourself, as the README shows (the Sarah and Mike invocations, and the support-team skill change in part 4).
