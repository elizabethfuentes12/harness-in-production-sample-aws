"""Part 2: host the agent on AgentCore Runtime.

BedrockAgentCoreApp is the web server that AgentCore Runtime talks to: it serves
POST /invocations and GET /ping on port 8080. @app.entrypoint marks the function
that handles each request. Each session runs in its own microVM, so this module,
and this agent, belong to one session.
"""

from bedrock_agentcore.runtime import BedrockAgentCoreApp

from agent import create_agent

app = BedrockAgentCoreApp()
agent = create_agent()


@app.entrypoint
def invoke(payload):
    result = agent(payload["prompt"])
    return {"response": str(result)}


if __name__ == "__main__":
    app.run()
