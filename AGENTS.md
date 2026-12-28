# AGENTS.md

Sample for the video "Deploying Agents to The Cloud with Amazon Bedrock AgentCore Runtime": a customer service agent deployed to AgentCore in five parts. `README.md` is the step-by-step guide. Python 3.13, strands-agents 1.69, bedrock-agentcore 1.30, aws-opentelemetry-distro 0.21, AgentCore CLI 1.6, `AWS_REGION=us-east-1`.

## Commands

```bash
uv run --project part-2-runtime --with pytest --with pyyaml pytest tests      # must pass
uvx ruff check part-1-harness part-2-runtime part-3-memory part-4-s3-files tests scripts
uvx ruff format --check part-1-harness part-2-runtime part-3-memory part-4-s3-files tests scripts
uvx cfn-lint part-4-s3-files/s3files.yaml
python scripts/build_notebook.py   # after any README change: docs/walkthrough.ipynb is generated
python scripts/build_diagrams.py   # after editing a diagram: docs/images/*.svg|png are generated (needs rsvg-convert)
```

## Layout

One folder per part of the video (part 5 has no code). Parts 2 to 4 each hold a complete agent that the README copies into the AgentCore CLI project; they differ only in `main.py`, and part 4 also holds its CloudFormation template.

## Gotchas

- `agent.py`, `customer_service_tools.py`, `system-prompt.md`, `pyproject.toml` and `skills/` must stay identical in parts 2, 3 and 4 (a test checks it). Edit part 2, then copy to 3 and 4.
- Part 4 `main.py` is part 3 `main.py` plus `skills_dir=os.environ["SKILLS_DIR"]`, nothing else (a test checks it).
- Tests parse the README: the `cp -R ../part-N-*/{...}` lists must match each folder, and the parts must appear in order.
- Do not reword the `$10 credit` line in `skills/order-tracking/SKILL.md`: the README changes it with `sed`.
- `botocore` is not pinned in `pyproject.toml`: the CLI template pin `botocore[crt] ~= 1.43.0` conflicts with bedrock-agentcore 1.30 (needs >= 1.44.15).
- The memory must be named `CustomerMemory`: the CLI sets `MEMORY_CUSTOMERMEMORY_ID` from the name. Retrieval namespaces `/users/{actorId}/facts` and `/users/{actorId}/preferences` are the CLI defaults for SEMANTIC and USER_PREFERENCE.
- Long-term memory extraction is asynchronous and can take a minute or more; only events created after a strategy is ACTIVE are extracted. Call it "extraction", not embedding or indexing.
- Each session is its own microVM: a module-level agent belongs to one session. With memory, the agent is created on the first request because it needs the actor ID. `actor_id` comes from the payload in this demo only.
- `AgentSkills` reads the skills folder when the `Agent` is created, so a skill edited in S3 applies to the next new session.
- S3 Files in PUBLIC network mode needs `platformVersion: V2`. The bucket in `s3files.yaml` is kept on stack deletion (`DeletionPolicy: Retain`).
- The CLI sends no actor ID to a harness (`--user-id` is `runtimeUserId`), so `part-1-harness/invoke.py` calls `InvokeHarness` with boto3 and passes `region_name` explicitly.
- Do not add "Please remember that" to harness prompts: memory stores the fact anyway, and the model then says it cannot remember between chats.
- Ruff settings live in `[tool.ruff]` of each part's `pyproject.toml` (line length 120).

## Boundaries

- Always: keep the code simple enough to explain line by line on screen; the CLI does the infrastructure (memory, S3 Files IAM, observability).
- Ask first: adding a dependency, a helper module, or a resource to `s3files.yaml`.
- Never: commit account IDs, ARNs or credentials (fixtures use `111111111111`); show `agentcore status` output unmasked (it contains the account ID); hand-edit `docs/walkthrough.ipynb` or the PNGs in `docs/images/`.
