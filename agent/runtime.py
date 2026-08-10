"""
Amazon Bedrock AgentCore Runtime

runtime.py
  └─ HTTP 受信
  └─ prompt 検証
  └─ agent(prompt) を呼ぶ
  └─ 応答テキストを返す
"""

from typing import Any

from bedrock_agentcore import BedrockAgentCoreApp

from agent_factory import (
    create_agent,
    create_mcp_client,
    create_model,
)

# HTTP で動作する Agent アプリケーションを作成
app = BedrockAgentCoreApp()

# Runtimeプロセスの起動時に生成
model = create_model()
mcp_client = create_mcp_client()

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

    with mcp_client:
        # list_tools_sync() は Gateway が公開している Tool一覧を取得して、
        # Strands の AgentTool として扱える形に変換してくれる
        tools = mcp_client.list_tools_sync()

        print([tool.tool_name for tool in tools])

        agent = create_agent(
            model=model,
            tools=tools,
        )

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
