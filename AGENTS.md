# AGENTS.md

Public sample for the YouTube video "Deploying Agents to The Cloud with Amazon Bedrock AgentCore Runtime" (Elizabeth Fuentes). Order (Eli, 7-Dec-2026): 1 managed harness (no agent code, memory explained), 2 own agent on Runtime, 3 add AgentCore Memory, 4 skills on S3 Files with no VPC, 5 built-in observability. The README is the step-by-step guide and follows the video's story; keep both in sync.

## Structure

| Path | What it is |
|---|---|
| `README.md` | The steps, with every command. Headings are questions (AEO) |
| `part-2-runtime/agent.py` | Part 2 (your own agent): `create_agent(session_manager=None, skills_dir=...)`, a plain Strands agent that runs on a laptop |
| `part-2-runtime/customer_service_tools.py`, `part-2-runtime/skills/` | Copied unchanged from `aws-samples/sample-strands-agents-hands-on-workshop` `samples/05-deploy` |
| `part-2-runtime/system-prompt.md` | The customer service instructions, used by `agent.py` |
| `part-2-runtime/main.py` | `BedrockAgentCoreApp` + `@app.entrypoint`, one module-level agent per microVM (session) |
| `part-3-memory/` | A complete agent folder (copy of part 2's agent code, kept identical by a test) with its own `main.py`: part 2 + `connect_memory(actor_id, session_id)`; agent created on the first request |
| `part-4-s3-files/` | Same, with `main.py` = part 3 + `skills_dir=os.environ["SKILLS_DIR"]` (a test enforces that this is the only change) |
| `part-1-harness/system-prompt.md`, `part-1-harness/tools.json` | Part 1: the product assistant instructions and its tool (remote MCP, Exa) |
| `part-1-harness/invoke.py` | Part 1 memory test: `InvokeHarness` (boto3) with `actorId`, because the CLI sends no actor ID to a harness (`--user-id` is `runtimeUserId`, checked in CLI 1.6.0) |
| `part-4-s3-files/s3files.yaml`, `part-4-s3-files/runtime-s3files.json` | Step 4: bucket, S3 Files role, file system, access point; runtime fields for `agentcore.json` |
| `docs/walkthrough.ipynb` | Every README command, part by part, for copy and paste (generated: `python scripts/build_notebook.py`; a test fails if it is stale) |
| `docs/images/`, `scripts/build_diagrams.py` | The README diagrams (SVG source + PNG shown). Edit the script, then `python scripts/build_diagrams.py` (needs `rsvg-convert`) |
| `tests/` | Unit tests, no AWS calls |

## Layout rule

Keep the repo root short: README, LICENSE, AGENTS.md, and one folder per part of the video (`part-1-harness`, `part-2-runtime`, `part-3-memory`, `part-4-s3-files`; part 5 has no code), plus `docs`, `scripts`, `tests`. Everything a part needs lives in its folder, including its infra. Tool config is hidden (`.pytest.ini`, `.ruff.toml`); generated and written material goes in `docs/`. The README has no file tree on purpose; the table above is the map.

## Commands

```bash
uv run --project part-2-runtime --with pytest --with pyyaml pytest   # 25 tests
uvx ruff check part-1-harness part-2-runtime part-3-memory part-4-s3-files tests scripts && uvx ruff format --check part-1-harness part-2-runtime part-3-memory part-4-s3-files tests scripts
python scripts/build_notebook.py   # after any README change
python scripts/build_diagrams.py   # after editing a diagram in the script
uvx cfn-lint part-4-s3-files/s3files.yaml
```

Deploy and run: follow `README.md` (AgentCore CLI >= 1.6.0, `AWS_REGION=us-east-1`).

## Dependencies

Tested with strands-agents 1.69.0, bedrock-agentcore 1.30.0, aws-opentelemetry-distro 0.21.0, botocore 1.44.20, Python 3.13, AgentCore CLI and @aws/agentcore-cdk 1.6.0. No secrets or account IDs in the repo.

## Conventions and gotchas

- Changes go straight to `main`, no pull requests (Eli, 9-Dec-2026).
- Long-term memory extraction is asynchronous; the docs say it "may take a minute or more". Only events created after a strategy is ACTIVE are extracted. Say "extraction", not embedding or indexing.

- Simple code for a video: every line is explained on screen. No helpers or wrappers; the CLI does the infrastructure (memory, S3 Files IAM, observability).
- `bedrock-agentcore` 1.30.0 needs botocore >= 1.44.15, so the CLI 1.6.0 template pin `botocore[crt] ~= 1.43.0` is left out of `part-2-runtime/pyproject.toml` (it makes the dependencies unsolvable).
- The CLI sets `MEMORY_<NAME uppercased>_ID` on runtimes; the memory must be named `CustomerMemory` for `MEMORY_CUSTOMERMEMORY_ID`. Retrieval namespaces `/users/{actorId}/facts` and `/users/{actorId}/preferences` are the CLI defaults for SEMANTIC and USER_PREFERENCE; the SDK fills `{actorId}`.
- `AgentSkills` loads filesystem skills when the `Agent` is created (per session), so an edited skill in S3 applies to the next new session.
- Each session is its own microVM, so a module-level agent is one session's agent (step 1); with memory it is created on the first request (step 2). `actor_id` comes from the payload in this demo only. Steering rule from the workshop was removed: not part of the story.
- S3 Files mount in PUBLIC mode needs `platformVersion: V2`; the CLI validates it and the CDK grants `s3files:*` mount actions scoped to the access point. PUBLIC mode is Preview.
- Each part 2 to 4 folder is complete and runs on its own: agent code is copied into all three (a test fails if the copies differ; edit part 2, then copy to 3 and 4). The README copies the whole part folder into the CLI project (`cp -R ../part-N-*/{...} app/CustomerAgent/`). Tests check each README copy list against the folder and the part order. Part 1 runs with `uv run --with boto3`. Each part folder has a short README.md.

## Verified in AWS (8-Dec-2026, part 1 only)

- Part 1 flow (video and README): `agentcore create --name StoreHarness` (no `--template`: `empty` is the default), `agentcore add harness --name store`, then write the instructions into `app/store/system-prompt.md` and replace `tools: []` in `app/store/harness.yaml`. `part-1-harness/system-prompt.md` and `part-1-harness/tools.json` stay as the reference text.

Part 1 ran for real with CLI 1.6.0 in a demo account, us-east-1:
- `agentcore deploy` prints: created default deployment target, verifying AWS account, synthesizing CloudFormation templates, checking deployed workload build modes, enabling CloudWatch Transaction Search, `bootstrapping aws://...` (only if CDKToolkit is missing or older than version 30), deploying `AgentCore-StoreHarness-default` (about 4 minutes), `deployed project 'StoreHarness' to target 'default'`.
- `agentcore invoke --harness` prints JSON (`transcript[]`); `| jq -r '.transcript[1:][] | .name // .text'` shows the tool name (`exa_web_search_exa`, Exa works with no key) and the answer.
- `agentcore status` prints JSON with `resources[0].arn` (it contains the account ID: never show it unmasked).
- Harness managed memory: strategies `semantic` (`/actors/{actorId}/facts/`) and `summarization` (`/actors/{actorId}/summaries/{sessionId}/`). After about 2 minutes Sarah's fact "uses a MacBook Air with only USB-C ports" existed; her new session answered for a MacBook Air, Mike's asked for his laptop model.
- Do not add "Please remember that" to the prompt: memory stores it anyway, and the model then says it cannot remember between chats.
- boto3 does not read `AWS_REGION` on its own here, so `part-1-harness/invoke.py` passes `region_name=os.environ.get("AWS_REGION")`.

## Verified in AWS (9-Dec-2026, parts 2 to 5 with Kiro)

Parts 2 to 5 ran for real through Kiro (Agent Toolkit for AWS) in the demo account; what Kiro produced is in `docs/prompts.md` ("What Kiro produced in the video"). Checked: the session keeps the conversation after the follow-up fix; memory recalls Sarah's "email, never phone" in a new session and Mike has none; the $10 to $25 skill change in S3 reaches a new session in under a minute with no redeploy; the AgentCore Observability trace of `mike-keyboard-session-000000000000001` has 23 spans, including the memory calls, `lookup_customer`, `get_order_history` and `execute_tool skills`, whose output shows `Location: /mnt/s3files/skills/order-tracking/SKILL.md`. The README's part 4 and 5 session and prompt now match the video. Kiro's exact commands come from its kiro-cli session logs; in part 4 it edited `part-2-runtime/agent.py` (reads `SKILLS_DIR`), not `main.py`. `part-4-s3-files/s3files.yaml` keeps the bucket on stack deletion (`DeletionPolicy: Retain`).

## License and security review (after 9-Dec-2026)

LICENSE is MIT No Attribution with `Copyright Amazon.com, Inc. or its affiliates`, the same text as the other `*-sample-for-aws` repos. Security review: no secrets or account IDs in the tree or history (fixtures use `111111111111`); cfn-lint clean; bandit only low findings; pip-audit reports 3 CVEs in transitive `opentelemetry-api` / `opentelemetry-propagator-jaeger` 1.44.0 (fixed in 1.45.x), not pinned here. README section "What should I change before I use this in production?" lists the demo-only shortcuts.

## Diagrams (added after the 9-Dec-2026 run)

Six diagrams in `docs/images/` (architecture and one per part), drawn by `scripts/build_diagrams.py` as plain SVG and rendered to PNG; the README embeds the PNGs (no Mermaid). GitHub repo description and topics were set with `gh repo edit`. Agent skills under `agent/skills/` are untouched on purpose: the video edits the `$10 credit` line.

## State (7-Dec-2026)

Restructured so the code grows with the video: harness first, then the agent and one `main.py` per Runtime step (now `part-2-runtime`, `part-3-memory`, `part-4-s3-files`). 21 unit tests, ruff and cfn-lint pass. Validated offline with AgentCore CLI 1.6.0: `create`, `add runtime`, `add memory`, the `jq` edit and `build` for steps 1, 2 and 3; step 1 `main.py` served `GET /ping` → `Healthy` locally. **Nothing deployed or invoked in AWS yet.** Not committed or pushed.
