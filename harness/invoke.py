"""Invoke the product assistant harness as one user (actor) in one session.

The AgentCore CLI sends no actor ID to a harness, so this uses InvokeHarness from the
AWS SDK, as the harness memory docs do. Memory is isolated by actor ID and session ID.

    python invoke.py <actor-id> <session-id> "<prompt>"

HARNESS_ARN comes from `agentcore status --json` in the StoreHarness project.
"""

import os
import sys

import boto3


def ask(actor_id, session_id, prompt):
    client = boto3.client("bedrock-agentcore", region_name=os.environ.get("AWS_REGION"))
    response = client.invoke_harness(
        harnessArn=os.environ["HARNESS_ARN"],
        actorId=actor_id,
        runtimeSessionId=session_id,
        messages=[{"role": "user", "content": [{"text": prompt}]}],
    )
    for event in response["stream"]:
        text = event.get("contentBlockDelta", {}).get("delta", {}).get("text")
        if text:
            print(text, end="", flush=True)
    print()


if __name__ == "__main__":
    ask(*sys.argv[1:4])
