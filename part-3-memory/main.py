"""Part 3: add AgentCore Memory.

Same entrypoint as part 2. The agent is created on the first request of the session,
because the memory needs to know who is talking (actor_id) and in which conversation
(session_id). The AgentCore CLI sets MEMORY_CUSTOMERMEMORY_ID for the memory named
CustomerMemory.
"""

import os

from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig, RetrievalConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
from bedrock_agentcore.runtime import BedrockAgentCoreApp

from agent import create_agent

app = BedrockAgentCoreApp()
agent = None


def connect_memory(actor_id, session_id):
    config = AgentCoreMemoryConfig(
        memory_id=os.environ["MEMORY_CUSTOMERMEMORY_ID"],
        actor_id=actor_id,
        session_id=session_id,
        # Long-term memory to bring back: facts and preferences about this actor.
        retrieval_config={
            "/users/{actorId}/facts": RetrievalConfig(),
            "/users/{actorId}/preferences": RetrievalConfig(),
        },
    )
    return AgentCoreMemorySessionManager(config, region_name=os.environ.get("AWS_REGION"))


@app.entrypoint
def invoke(payload, context):
    global agent
    if agent is None:
        # Demo only: production takes actor_id from the signed-in user, not from the payload.
        agent = create_agent(session_manager=connect_memory(payload["actor_id"], context.session_id))
    result = agent(payload["prompt"])
    return {"response": str(result)}


if __name__ == "__main__":
    app.run()
