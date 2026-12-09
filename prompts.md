# Prompts for your coding assistant

Parts 2 to 4 of the walkthrough can be run by a coding assistant (the video uses Kiro; Claude Code works the same way). You ask for the result; the assistant runs the AgentCore CLI commands of the [README](README.md) for you. When it adds the runtime, the CLI writes `app/<runtime>/AGENTS.md`, instructions for coding agents (entrypoint in `main.py` with `BedrockAgentCoreApp` and `@app.entrypoint`, dependencies in `pyproject.toml`, resource IDs such as `MEMORY_<NAME>_ID` from environment variables), and the assistant follows it.

Run the assistant from the repository root, with AWS credentials and `AWS_REGION=us-east-1` in the shell. Review every command before you approve it: `agentcore deploy` and `aws cloudformation deploy` create resources in your account. The code in `steps/` is the reference result of each prompt. Part 1 (managed harness) is done by hand, so you learn the commands first.

## Part 2: deploy my own agent

```text
Deploy the agent in the agent folder to AgentCore Runtime, on platform version V2, and show me main.py before you deploy.
```

Reference: `steps/2-runtime/main.py`. Then test it (README, part 2).

## Part 3: add AgentCore Memory

```text
Add AgentCore Memory to my agent, so it remembers each customer's facts and preferences across sessions. The customer is the actor. Show me the diff before you deploy.
```

Reference: `steps/3-memory/main.py`.

## Part 4: skills on S3 Files

```text
Move my agent's skills to S3 Files, with no VPC, using the CloudFormation template in infra/. Show me agentcore.json and the diff before you deploy.
```

Reference: `steps/4-s3-files/main.py`, `infra/runtime-s3files.json`. Then change the skill yourself, as the support team (README, part 4).
