# Harness in production: deploy agents to the cloud with Amazon Bedrock AgentCore

Standing an agent up locally is fast. Production is where the work explodes: the moment it has to serve more than one user, it needs concurrency, isolation, identity, state and scaling. This repository deploys a customer service agent for an online electronics store to [Amazon Bedrock AgentCore](https://aws.amazon.com/bedrock/agentcore/) in two ways: as a managed harness with no agent code (part 1), and as your own agent on AgentCore Runtime (parts 2 to 4, each adding one thing to the code of the part before). Part 5 shows the built-in observability. Parts 2 to 4 can also be run by a coding assistant (Kiro, Claude Code): the prompts are in [`prompts.md`](prompts.md), and the assistant runs the same AgentCore CLI commands shown here.

![Architecture: the customer service agent on Amazon Bedrock AgentCore, with the harness, Runtime, Memory, S3 Files and Observability](images/architecture.png)


| Part | Code | What you add | What you see |
|---|---|---|---|
| [1. Managed harness](#how-do-i-run-an-agent-without-writing-agent-code) | `harness/system-prompt.md`, `harness.yaml` tools | A product assistant as an AgentCore harness: instructions and one MCP tool | An agent with no agent code, and managed AgentCore Memory |
| [2. Your own agent on Runtime](#how-do-i-deploy-my-own-agent-to-agentcore-runtime) | `agent/agent.py`, `steps/2-runtime/main.py` | `BedrockAgentCoreApp` and an entrypoint | Sarah (`C-1001`) asks about her orders in the cloud; a new session forgets her |
| [3. Memory](#how-does-my-agent-remember-a-customer-across-sessions) | `steps/3-memory/main.py` | AgentCore Memory, isolated by actor ID and session ID | A new session recalls Sarah's preference; Mike (`C-1002`) has none |
| [4. S3 Files](#how-do-i-change-a-skill-without-redeploying) | `steps/4-s3-files/main.py` | Skills on an S3 Files mount, no VPC | The support team edits a skill in S3; the next session follows it |
| [5. Observability](#how-do-i-see-what-my-agent-did) | none | Nothing: it is built in | Mike's session as a trace |

## What's in this repository

```text
walkthrough.ipynb            every command of this README, part by part, to copy into a terminal
prompts.md                   parts 2 to 4 as prompts for a coding assistant (Kiro, Claude Code)
harness/system-prompt.md     part 1: the product assistant's instructions
harness/tools.json           part 1: the harness tool (a remote MCP server)
harness/invoke.py            part 1: invoke the harness with an actor ID (AWS SDK) to test memory
agent/                       your own agent, copied into the AgentCore project in part 2
  agent.py                   create_agent(): instructions, three tools, skills
  customer_service_tools.py  lookup_customer, get_order_history, process_refund (mock data)
  system-prompt.md           the customer service instructions
  skills/                    order-tracking, refund-processing, account-troubleshooting
  pyproject.toml             dependencies
steps/2-runtime/main.py      part 2: the AgentCore entrypoint
steps/3-memory/main.py       part 3: part 2 plus AgentCore Memory
steps/4-s3-files/main.py     part 4: part 3 plus the skills folder from S3 Files
infra/s3files.yaml           part 4: bucket, S3 Files file system and access point
infra/runtime-s3files.json   part 4: the runtime fields that mount S3 Files
tests/                       unit tests (no AWS calls)
scripts/build_notebook.py    regenerates walkthrough.ipynb from this README
scripts/build_diagrams.py    regenerates images/ (the diagrams in this README, SVG and PNG)
images/                      the diagrams shown in this README
```

## What do I need before I start?

- An AWS account and credentials for `us-east-1`, with access to Anthropic Claude models in Amazon Bedrock. The Strands agent uses the Strands default Bedrock model (Claude Sonnet 4.6 in strands-agents 1.69); the harness uses Claude Sonnet 5.5 (the AgentCore CLI default).
- Node.js 20.12 or later and the AgentCore CLI 1.6.0 or later. If an older Python `agentcore` command answers, run `pip uninstall bedrock-agentcore-starter-toolkit` first.
- Python 3.13, [uv](https://docs.astral.sh/uv/), the AWS CLI, `jq` and `uuidgen`.

```bash
npm install -g @aws/agentcore
agentcore --version
export AWS_REGION=us-east-1
```

Each step creates AWS resources that cost money. [Clean up](#how-do-i-remove-everything) when you finish.

## How do I run an agent without writing agent code?

From the repository root.

An agent is a model plus its harness: the loop, the tools, the memory and the environment around the model. With the [AgentCore harness](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness.html) you write no agent code: you declare the agent and AgentCore runs it, each session in its own microVM. This one is a product assistant for the store: its instructions are in `harness/system-prompt.md` and its one tool is the remote MCP server in `harness/tools.json`.

This sample uses the AgentCore CLI. You can also use the AgentCore console, the AWS SDKs, or infrastructure as code (AWS CloudFormation, AWS CDK, Terraform; see the [infrastructure as code samples](https://github.com/awslabs/agentcore-samples/tree/main/04-infrastructure-as-code)).

![Part 1: config files deployed as an AgentCore harness, with a remote MCP tool and managed memory](images/part1-harness.png)


```bash
agentcore create --name StoreHarness
cd StoreHarness
agentcore add harness --name store
cp ../harness/system-prompt.md app/store/system-prompt.md   # or write the instructions in that file
```

`agentcore add harness` adds the harness to `agentcore/agentcore.json` and writes `app/store/system-prompt.md` (a generic "You are a helpful assistant") and `app/store/harness.yaml` (model, tools, memory and the other settings, each with a commented example). In `app/store/harness.yaml`, replace `tools: []` with the web search MCP server (the same tool as `harness/tools.json`):

```yaml
tools:
  - type: remote_mcp
    name: exa
    config:
      remoteMcp:
        url: https://mcp.exa.ai/mcp
```

The same file holds skills, environment variables, invocation limits, VPC networking and file system mounts, session timeouts and a custom JWT authorizer. Managed memory is on by default (`memory: managedMemoryConfiguration: {}`). Then deploy and invoke:

```bash
agentcore deploy
agentcore invoke --harness store --session-id "$(uuidgen)" \
  --prompt "Does a USB-C hub work with a MacBook Air? Search the web and cite your source."
agentcore status --json    # copy the harness ARN for the memory test
cd ..
```

The harness also gets managed AgentCore Memory, which lets it remember a user after a session ends. **Short-term memory** keeps the events of one conversation; **long-term memory** extracts what lasts, like facts and preferences. AgentCore Memory isolates both by two IDs: the **actor** (the user) and the **session** (the conversation). Events are stored under the actor ID and session ID; long-term records under the actor ID.

To test it across sessions, the harness needs the actor ID. The AgentCore CLI sends none (its `--user-id` is separate from the memory actor ID), so `harness/invoke.py` calls `InvokeHarness` from the AWS SDK with `actorId`, as the [harness memory docs](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-memory.html) do. It needs the harness ARN, which `agentcore status --json` prints:

```bash
export HARNESS_ARN=$(cd StoreHarness && agentcore status --json | jq -r '.resources[0].arn')
uv run --project agent python harness/invoke.py sarah sarah-laptop-session-0000000000000001 \
  "I use a MacBook Air with only USB-C ports."
```

Long-term memory extraction is an asynchronous process that runs in the background: it may take a minute or more before a new conversation is available ([save and retrieve insights](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/long-term-saving-and-retrieving-insights.html)). Then ask in a new session as Sarah, and as Mike:

```bash
uv run --project agent python harness/invoke.py sarah sarah-hub-session-00000000000000001 \
  "Which USB-C hub should I buy for my laptop?"
uv run --project agent python harness/invoke.py mike mike-hub-session-000000000000000001 \
  "Which USB-C hub should I buy for my laptop?"
```

Sarah's new session knows her laptop. Mike's doesn't: memory is isolated by actor ID. The harness's managed memory has two strategies, semantic facts under `/actors/{actorId}/facts/` and session summaries; to see what was extracted for Sarah:

```bash
aws bedrock-agentcore list-memory-records --memory-id <memory ID from aws bedrock-agentcore-control get-harness> \
  --namespace /actors/sarah/facts/ --query 'memoryRecordSummaries[].content.text'
```

The harness reaches tools through MCP servers, AgentCore Gateway or built-in tools. An agent you already have, with its own tools in code, goes to AgentCore Runtime: parts 2 to 4.

Docs: [harness tools](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-tools.html), [models and instructions](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-models.html).

## How do I deploy my own agent to AgentCore Runtime?

`agent/agent.py` is a customer service agent for an online electronics store, built with [Strands Agents](https://strandsagents.com). It has customer service instructions, three tools and three skills. A skill is a markdown file with instructions for one task; the agent activates the one it needs. The order-tracking skill offers a $10 credit when an order is late.

```bash
cd agent
uv run python agent.py "Hi, I am customer C-1001. What are my recent orders?"
cd ..
```

To host it, the only code change is the entrypoint. `BedrockAgentCoreApp` creates the runtime app (the HTTP server that AgentCore Runtime calls, see the [HTTP protocol contract](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-http-protocol-contract.html)), `@app.entrypoint` marks the function that receives each request, and `app.run()` runs the same file locally. That is all of `steps/2-runtime/main.py`:

```python
app = BedrockAgentCoreApp()
agent = create_agent()

@app.entrypoint
def invoke(payload):
    result = agent(payload["prompt"])
    return {"response": str(result)}

if __name__ == "__main__":
    app.run()
```

Each session runs in its own microVM, so the module-level `agent` belongs to one session and keeps that conversation.

![Part 2: AgentCore Runtime routes each session ID to its own microVM](images/part2-runtime.png)

Create a project (from the repository root):

```bash
agentcore create --name CustomerService --template empty
cd CustomerService
```

```text
CustomerService/
  agentcore/
    agentcore.json      every resource of the project (runtimes, memories, harnesses, ...)
    aws-targets.json    the account and Region to deploy to (filled on the first deploy)
    .env.local          local secrets, git-ignored
    cdk/                the infrastructure code the CLI generates and deploys
  app/                  agent code, one folder per runtime
```

Add a runtime. The CLI writes it into `agentcore.json` (`"build": "CodeZip"`, `"entrypoint": "main.py"`, `"platformVersion": "V2"`) and creates `app/CustomerAgent/`. On V2, sessions start in under 2 seconds regardless of image size.

```bash
agentcore add runtime --name CustomerAgent --language python --protocol HTTP --platform-version V2
cp -R ../agent/{agent.py,customer_service_tools.py,system-prompt.md,skills,pyproject.toml} app/CustomerAgent/
cp ../steps/2-runtime/main.py app/CustomerAgent/main.py
(cd app/CustomerAgent && uv sync)
agentcore dev
```

In a second terminal, from `CustomerService/`, ask as Sarah:

```bash
agentcore invoke --local --runtime CustomerAgent \
  --session-id sarah-local-session-0000000000000001 \
  --payload '{"prompt": "Hi, I am customer C-1001. What are my recent orders?"}'
```

Stop `agentcore dev` and deploy. The CLI packages the code as a zip (no Docker), creates the runtime and turns on observability:

```bash
agentcore deploy
agentcore invoke --runtime CustomerAgent \
  --session-id sarah-orders-session-000000000000001 \
  --payload '{"prompt": "Hi, I am customer C-1001. What are my recent orders?"}'
agentcore invoke --runtime CustomerAgent \
  --session-id sarah-orders-session-000000000000001 \
  --payload '{"prompt": "Which of those orders is still on its way?"}'
```

The follow-up works because the session keeps the conversation. Now Sarah states a preference, and asks for it in a new session:

```bash
agentcore invoke --runtime CustomerAgent \
  --session-id sarah-prefs-session-0000000000000001 \
  --payload '{"prompt": "I am C-1001. Please always contact me by email, never by phone."}'
agentcore invoke --runtime CustomerAgent \
  --session-id sarah-check-session-0000000000000001 \
  --payload '{"prompt": "I am C-1001. Do I have any contact preferences with you?"}'
```

The agent doesn't know: a new session is a new microVM, and by default a session ends after 15 idle minutes or 8 hours in total. The harness had memory; this agent doesn't yet. A session ID must be at least 33 characters.

Docs: [get started with the AgentCore CLI](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-get-started-cli.html), [Runtime sessions](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-sessions.html).

## How does my agent remember a customer across sessions?

Add AgentCore Memory, which the harness had in part 1. Here the actor is the customer. Long-term records live under the actor ID (`/users/{actorId}/facts`, `/users/{actorId}/preferences`).

![Part 3: the agent saves events to AgentCore Memory, which extracts long-term records the agent retrieves](images/part3-memory.png)


`steps/3-memory/main.py` is part 2 plus a session manager. The agent is created on the first request of the session, because the memory needs the actor ID (from the payload) and the session ID (from the request context):

```python
@app.entrypoint
def invoke(payload, context):
    global agent
    if agent is None:
        agent = create_agent(session_manager=connect_memory(payload["actor_id"], context.session_id))
    result = agent(payload["prompt"])
    return {"response": str(result)}
```

Add the memory and the new entrypoint. The CLI sets `MEMORY_CUSTOMERMEMORY_ID` on the runtime for a memory named `CustomerMemory`:

```bash
agentcore add memory --name CustomerMemory --strategies SEMANTIC,USER_PREFERENCE
cp ../steps/3-memory/main.py app/CustomerAgent/main.py
agentcore deploy
```

Repeat the two calls, now with `actor_id`. Long-term memory is extracted in the background, so wait a minute or two between them:

```bash
agentcore invoke --runtime CustomerAgent \
  --session-id sarah-prefs-session-0000000000000002 \
  --payload '{"prompt": "I am C-1001. Please always contact me by email, never by phone.", "actor_id": "C-1001"}'
agentcore invoke --runtime CustomerAgent \
  --session-id sarah-check-session-0000000000000002 \
  --payload '{"prompt": "I am C-1001. Do I have any contact preferences with you?", "actor_id": "C-1001"}'
```

This time the agent answers: email, never phone. Mike asks the same question and has no preferences on file:

```bash
agentcore invoke --runtime CustomerAgent \
  --session-id mike-check-session-00000000000000001 \
  --payload '{"prompt": "I am C-1002. Do I have any contact preferences with you?", "actor_id": "C-1002"}'
```

In this sample the caller sends `actor_id`. In production, authenticate users with AgentCore Runtime inbound authentication (your identity provider) and derive the actor ID from that sign-in, instead of trusting the payload.

Docs: [add memory to an existing agent](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory-get-started.html#memory-add-to-existing-agent), [harness memory and actor ID](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-memory.html).

## How do I change a skill without redeploying?

The skills ship inside the code package, so changing a policy (like the credit for a late order) needs a developer and a redeploy. With [S3 Files](https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-s3-files-mount-agents-outside-vpc), the skills live in an S3 bucket that shows up as a folder in every session. On platform version V2, in PUBLIC network mode, the mount needs no VPC. This mount mode is in preview.

![Part 4: the support team edits a skill in S3, mounted into the session microVM through S3 Files](images/part4-s3-files.png)


Create the bucket, the file system and the access point, and upload the skills:

```bash
aws cloudformation deploy --template-file ../infra/s3files.yaml \
  --stack-name customer-agent-s3files --capabilities CAPABILITY_IAM
output() { aws cloudformation describe-stacks --stack-name customer-agent-s3files \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
BUCKET=$(output BucketName)
AP_ARN=$(output AccessPointArn)
aws s3 cp --recursive ../agent/skills "s3://$BUCKET/customer-agent/skills/"
```

Add the fields in `infra/runtime-s3files.json` to the runtime in `agentcore/agentcore.json`. The CLI adds the S3 Files permissions to the runtime's execution role. `steps/4-s3-files/main.py` is part 3 with one change: `skills_dir=os.environ["SKILLS_DIR"]`.

```bash
jq --arg ap "$AP_ARN" '(.runtimes[] | select(.name == "CustomerAgent")) += {
  platformVersion: "V2",
  networkMode: "PUBLIC",
  filesystemConfigurations: [{s3FilesAccessPoint: {accessPointArn: $ap, mountPath: "/mnt/s3files"}}],
  envVars: [{name: "SKILLS_DIR", value: "/mnt/s3files/skills"}]
}' agentcore/agentcore.json > agentcore/agentcore.json.new && mv agentcore/agentcore.json.new agentcore/agentcore.json
cp ../steps/4-s3-files/main.py app/CustomerAgent/main.py
agentcore deploy
```

Now act as the support team. Mike's keyboard is late; raise the credit from $10 to $25 in S3:

```bash
aws s3 cp "s3://$BUCKET/customer-agent/skills/order-tracking/SKILL.md" SKILL.md
sed -i.bak 's/\$10 credit/$25 credit/' SKILL.md   # or edit the line in your editor
aws s3 cp SKILL.md "s3://$BUCKET/customer-agent/skills/order-tracking/SKILL.md"

agentcore invoke --runtime CustomerAgent \
  --session-id mike-keyboard-session-000000000000001 \
  --payload '{"prompt": "I am C-1002. My keyboard order is late. What can you do?", "actor_id": "C-1002"}'
```

The agent reads the skills when a session's agent is created, so the change applies to the next new session, after a short sync from the bucket to the file system.

Docs: [file system configurations for AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-filesystem-configurations.html).

## How do I see what my agent did?

No tracing code to add, but one dependency must be in place before the deploy. Strands emits OpenTelemetry traces on its own; AgentCore collects them only when the AWS Distro for OpenTelemetry (ADOT) is in the agent's dependencies. `agent/pyproject.toml` already lists `aws-opentelemetry-distro`, so `agentcore deploy` runs the agent under ADOT and turns on CloudWatch Transaction Search. For LangChain, LlamaIndex, CrewAI or the OpenAI Agents SDK, see [third-party frameworks on AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/acv-third-party-frameworks-on-runtime.html).

![Part 5: Strands spans flow through ADOT and CloudWatch Transaction Search to AgentCore Observability](images/part5-observability.png)


```bash
agentcore traces runtime list --since 2h
agentcore logs runtime --since 2h
```

Open [AgentCore Observability](https://console.aws.amazon.com/bedrock-agentcore/observability), choose **Sessions**, and open `mike-keyboard-session-000000000000001`: the memory calls, the model calls, `lookup_customer`, `get_order_history` and the `skills` tool activating `order-tracking`, each as a span. The first spans can take about 10 minutes to appear after Transaction Search is turned on. The harness from part 1 is traced the same way. Estimated cost per session, trace and span is in preview in us-east-1, us-east-2 and us-west-2.

Docs: [get started with AgentCore Observability](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability-get-started.html).

## How do I remove everything?

```bash
cd CustomerService && agentcore remove all --yes && agentcore deploy --yes && cd ..
cd StoreHarness && agentcore remove all --yes && agentcore deploy --yes && cd ..
aws cloudformation delete-stack --stack-name customer-agent-s3files
```

The stack keeps the bucket, because a versioned bucket must be emptied first. Empty and delete it in the S3 console. The Runtime log groups also stay; delete them in CloudWatch if you no longer need them.

## What should I change before I use this in production?

This is a demo. Before real customers use it:

- **Actor ID.** The caller sends `actor_id` in the payload, so any caller can read another customer's memory. Derive it from the signed-in user with AgentCore Runtime inbound authentication.
- **Tools.** `process_refund` is a mock with no authorization check. A real refund tool must verify the caller owns the order and enforce limits in code, not only in the skill text.
- **Skills bucket.** The skills are the agent's instructions. Whoever can write to the bucket changes how the agent behaves, so give write access only to the support team and keep versioning on.
- **Network.** PUBLIC network mode lets the runtime reach the internet. The harness sends search queries to the third-party Exa MCP server (`https://mcp.exa.ai/mcp`, no key), so do not put customer data in those prompts.
- **Bucket.** The template blocks public access, encrypts, versions and requires TLS. Add access logging if your policy asks for it.

## How do I run the tests?

The tests check the agent, each step's entrypoint (memory isolated by actor ID and session ID, skills folder) and the files the steps pass to the CLI and to CloudFormation. They make no AWS calls.

```bash
uv run --project agent --with pytest --with pyyaml pytest
```

## License

MIT-0. See [LICENSE](LICENSE).
