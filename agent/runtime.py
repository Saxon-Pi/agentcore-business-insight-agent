"""
Amazon Bedrock AgentCore Runtime
"""

from typing import Any
from bedrock_agentcore import BedrockAgentCoreApp

from agent_factory import create_agent

# HTTP で動作する Agent アプリケーションを作成
app = BedrockAgentCoreApp()

# Runtimeプロセスの起動時に Agent を生成
agent = create_agent()

@app.entrypoint
def invoke(payload: dict[str, Any]) -> dict[str, str]:
    """
    HTTPリクエストを受け取り、Agent の回答を返却する

    Args:
        payload: HTTPリクエストの JSONペイロード

    Returns:
        Agent の回答を含むレスポンス
    """

    prompt = payload.get("prompt")

    if not isinstance(prompt, str) or not prompt.strip():
        return {
            "error": "prompt must be a non-empty string"
        }

    response = agent(prompt.strip())

    message_parts: list[str] = []

    # response から Agent の回答 (text) のみを抽出 
    for item in response.message.get("content", []):
        text = item.get("text")

        if isinstance(text, str) and text:
            message_parts.append(text)
    
    message = "\n".join(message_parts)

    return {
        "message": message
    }


if __name__ == "__main__":
    app.run()
