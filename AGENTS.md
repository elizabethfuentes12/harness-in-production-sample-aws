# AGENTS.md

Sample for the video "Deploying Agents to The Cloud with Amazon Bedrock AgentCore Runtime". It deploys a customer service agent for an online electronics store to Amazon Bedrock AgentCore in five parts: 1 managed harness (no agent code), 2 your own agent on Runtime, 3 AgentCore Memory, 4 skills on S3 Files with no VPC, 5 built-in observability. `README.md` is the step-by-step guide; keep it in sync with the code.

## Structure

| Path | What it is |
|---|---|
| `README.md` | The steps, with every command. Headings are questions (AEO) |
| `part-1-harness/` | Part 1: `system-prompt.md`, `tools.json` (remote MCP tool, Exa) and `invoke.py` (`InvokeHarness` with `actorId`, because the CLI sends no actor ID to a harness) |
| `part-2-runtime/` | Part 2: a complete agent. `agent.py` (`create_agent(session_manager=None, skills_dir=...)`, a plain Strands agent that runs on a laptop), `main.py` (`BedrockAgentCoreApp` + `@app.entrypoint`), mock tools, `skills/`, `system-prompt.md`, `pyproject.toml` |
| `part-3-memory/` | Part 3: the part 2 agent with a `main.py` that adds `connect_memory(actor_id, session_id)`; the agent is created on the first request |
| `part-4-s3-files/` | Part 4: part 3 with `skills_dir=os.environ["SKILLS_DIR"]` (a test enforces that this is the only change in `main.py`), plus `s3files.yaml` (bucket, S3 Files role, file system, access point) and `runtime-s3files.json` (runtime fields for `agentcore.json`) |
| `docs/` | `walkthrough.ipynb` (every README command, generated), `prompts.md` (parts 2 to 4 as prompts for a coding assistant), `images/` (README diagrams, SVG + PNG, and `icons/`) |
| `scripts/` | `build_notebook.py` (README to notebook), `build_diagrams.py` (diagrams) |
| `tests/` | Unit tests, no AWS calls |

Keep the repo root short: README, LICENSE, AGENTS.md, one folder per part, plus `docs`, `scripts`, `tests`. Everything a part needs lives in its folder. Part 5 has no code.

## Commands

```bash
uv run --project part-2-runtime --with pytest --with pyyaml pytest tests
uvx ruff check part-1-harness part-2-runtime part-3-memory part-4-s3-files tests scripts && uvx ruff format --check part-1-harness part-2-runtime part-3-memory part-4-s3-files tests scripts
python scripts/build_notebook.py   # after any README change
python scripts/build_diagrams.py   # after editing a diagram (needs rsvg-convert)
uvx cfn-lint part-4-s3-files/s3files.yaml
```

Deploy and run: follow `README.md` (AgentCore CLI >= 1.6.0, `AWS_REGION=us-east-1`).

## Dependencies

Tested with strands-agents 1.69.0, bedrock-agentcore 1.30.0, aws-opentelemetry-distro 0.21.0, botocore 1.44.20, Python 3.13, AgentCore CLI and @aws/agentcore-cdk 1.6.0. No secrets or account IDs in the repo; test fixtures use `111111111111`.

## Conventions and gotchas

- Ruff settings live in `[tool.ruff]` of each part's `pyproject.toml` (line length 120); tests and scripts use ruff defaults.
- Simple code for a video: every line is explained on screen. No helpers or wrappers; the CLI does the infrastructure (memory, S3 Files IAM, observability).
- Parts 2 to 4 each run on their own, so the agent code is copied into all three. A test fails if the copies differ: edit part 2, then copy to 3 and 4. The README copies the whole part folder into the CLI project (`cp -R ../part-N-*/{...} app/CustomerAgent/`); tests check each copy list against the folder and the part order.
- `customer_service_tools.py` and `skills/` come unchanged from `aws-samples/sample-strands-agents-hands-on-workshop` (`samples/05-deploy`). The README edits the `$10 credit` line of the order-tracking skill with `sed`, so do not reword it.
- `bedrock-agentcore` 1.30.0 needs botocore >= 1.44.15, so the CLI template pin `botocore[crt] ~= 1.43.0` is left out of `part-2-runtime/pyproject.toml` (it makes the dependencies unsolvable).
- The CLI sets `MEMORY_<NAME uppercased>_ID` on runtimes; the memory must be named `CustomerMemory` for `MEMORY_CUSTOMERMEMORY_ID`. Retrieval namespaces `/users/{actorId}/facts` and `/users/{actorId}/preferences` are the CLI defaults for SEMANTIC and USER_PREFERENCE; the SDK fills `{actorId}`.
- Long-term memory extraction is asynchronous; the docs say it "may take a minute or more". Only events created after a strategy is ACTIVE are extracted. Say "extraction", not embedding or indexing.
- Each session is its own microVM, so a module-level agent is one session's agent (part 2); with memory it is created on the first request (part 3). `actor_id` comes from the payload in this demo only.
- `AgentSkills` loads filesystem skills when the `Agent` is created (per session), so an edited skill in S3 applies to the next new session.
- S3 Files mount in PUBLIC mode needs `platformVersion: V2`; the CLI validates it and the CDK grants `s3files:*` mount actions scoped to the access point. PUBLIC mode is in preview. The bucket in `s3files.yaml` is kept on stack deletion (`DeletionPolicy: Retain`).
- Part 1: `agentcore create --name StoreHarness` (no `--template`, `empty` is the default), `agentcore add harness --name store`, then write the instructions into `app/store/system-prompt.md` and replace `tools: []` in `app/store/harness.yaml`. The files in `part-1-harness/` are the reference text.
- Harness managed memory uses the strategies `semantic` (`/actors/{actorId}/facts/`) and `summarization` (`/actors/{actorId}/summaries/{sessionId}/`). Do not add "Please remember that" to the prompt: memory stores it anyway, and the model then says it cannot remember between chats.
- `agentcore status` prints JSON with `resources[0].arn`, which contains the account ID: never show it unmasked.
- boto3 does not read `AWS_REGION` on its own here, so `part-1-harness/invoke.py` passes `region_name=os.environ.get("AWS_REGION")`.
- The diagrams use the AgentCore service icons and the official AWS Architecture Icons in `docs/images/icons/`.

## Current state

All five parts were run end to end in AWS (us-east-1, AgentCore CLI 1.6.0). The unit tests, ruff and cfn-lint pass offline.
