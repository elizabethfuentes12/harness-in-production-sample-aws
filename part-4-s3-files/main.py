"""Part 4: read the skills from S3 Files.

Same as part 3, with one change: the skills folder comes from SKILLS_DIR, the
S3 Files mount set in agentcore.json. Skills load when the agent is created, so
an edited skill applies to the next new session.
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
        agent = create_agent(
            session_manager=connect_memory(payload["actor_id"], context.session_id),
            skills_dir=os.environ["SKILLS_DIR"],  # new in part 4: the S3 Files mount
        )
    result = agent(payload["prompt"])
    return {"response": str(result)}


if __name__ == "__main__":
    app.run()
