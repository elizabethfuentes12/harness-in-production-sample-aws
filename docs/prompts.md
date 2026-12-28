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
| 2 | `Deploy my agent in part-2-runtime/ to AgentCore Runtime, without memory for now.` (then, if its `main.py` creates the agent inside the entrypoint: `In part-2-runtime/main.py, create the agent once when the file loads, so each session keeps its conversation. Then redeploy.`) | `part-2-runtime/main.py` |
| 3 | `Add AgentCore Memory to my agent, so it remembers each customer's facts and preferences across sessions. The customer is the actor. Then redeploy.` | `part-3-memory/main.py` |
| 4 | `Move my agent's skills to S3 Files, with no VPC, using the CloudFormation template in part-4-s3-files/. Then redeploy.` | `part-4-s3-files/main.py`, `part-4-s3-files/runtime-s3files.json` |

Then test each part yourself, as the README shows (the Sarah and Mike invocations, and the support-team skill change in part 4).

## What Kiro produced in the video

The assistant picks its own names and code, so your result can differ from the `part-*` folders. In the recording (Kiro with the Agent Toolkit for AWS, AgentCore CLI 1.6.0, December 2026):

| Part | What Kiro did |
|---|---|
| 2 | Ran `agentcore create --name scaf --template agent-python-strands --skip-install --skip-git` in a temporary folder and copied `agentcore/` into the workspace, then added the runtime to `agentcore.json` itself; project `storeagent`, runtime `agent` (CodeZip, `codeLocation: agent`), `agent/main.py`. Its first `main.py` created the agent inside the entrypoint; the follow-up prompt moved `agent = create_agent()` to module level. |
| 3 | `agentcore add memory --name StoreMemory --strategies SEMANTIC,USER_PREFERENCE`, then `agentcore deploy -y`. Memory `StoreMemory` (`SEMANTIC` and `USER_PREFERENCE`, namespaces `/users/{actorId}/facts` and `/users/{actorId}/preferences`). `main.py` reads `customer_id` from the payload as the actor and creates the agent per request with `AgentCoreMemorySessionManager`. Invoke with `{"customer_id": "C-1001", "prompt": "..."}`. |
| 4 | Deployed `part-4-s3-files/s3files.yaml` as stack `store-agent-s3files`, uploaded the skills to `customer-agent/skills/`, and added `platformVersion: V2`, `networkMode: PUBLIC`, the S3 Files mount at `/mnt/s3files` and `SKILLS_DIR=/mnt/s3files/skills` to the runtime. One change to the agent code: `part-2-runtime/agent.py` reads the skills folder from `SKILLS_DIR` and falls back to `agent/skills` (`main.py` unchanged). |

To remove what the video created: `agentcore remove all --yes && agentcore deploy --yes` in the project folder, then `aws cloudformation delete-stack --stack-name store-agent-s3files` (the bucket is kept; empty and delete it in the S3 console).
