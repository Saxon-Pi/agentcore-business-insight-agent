"""
Amazon Bedrock AgentCore Runtime
"""

from typing import Any
from bedrock_agentcore import BedrockAgentCoreApp

from agent_factory import create_agent

# HTTP で動作する Agent アプリケーションを作成
app = BedrockAgentCoreApp()

agent = create_agent()

@app.entrypoint
def invoke(payload: dict[str, Any]) -> dict[str, str]:
    print(payload)

    prompt = payload.get("prompt")

    if not isinstance(prompt, str) or not prompt.strip():
        return {
            "error": "prompt must be a non-empty string"
        }

    response = agent(prompt)

    return {
        "result": response.message
    }


if __name__ == "__main__":
    app.run()
