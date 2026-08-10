"""
AI Business Insight Agent で利用する
Strands Agent の生成処理を提供するモジュール

agent_factory.py
  └─ Strands Agent を生成
  └─ Model 設定
  └─ System Prompt 設定
  └─ MCP Tool を追加
"""

import os

from mcp.client.streamable_http import streamable_http_client
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp.mcp_client import MCPClient

from prompt import get_system_prompt

def create_model() -> BedrockModel:
    """
    BedrockModel を生成して返却する

    環境変数から AWS リージョンと Bedrock のモデル ID を取得し、
    Strands Agent が利用するモデルを作成する

    Returns:
        BedrockModel: 初期化済みの BedrockModel
    """

    aws_region = os.getenv("AWS_REGION", "ap-northeast-1")
    model_id = os.getenv(
        "BEDROCK_MODEL_ID",
        "global.anthropic.claude-sonnet-4-6",
    )

    return BedrockModel(
        model_id=model_id,
        region_name=aws_region,
        temperature=0.2,
        max_tokens=2048,
    )

def create_mcp_client() -> MCPClient:
    """
    AgentCore Gateway に接続する MCP Client を生成して返却する

    環境変数から Gateway URL を取得し、
    Gateway が公開する Tool を利用するための MCP Client を作成する

    Returns:
        MCPClient: AgentCore Gateway に接続する MCP Client
    """

    gateway_url = os.environ[
        "AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_URL"
    ]

    return MCPClient(
        lambda: streamable_http_client(gateway_url)
    )

def create_agent(
    model: BedrockModel,
    tools: list,
) -> Agent:
    """
    Strands Agent を生成して返却する

    BedrockModel、MCP Tool、System Prompt を設定し、
    Tool を利用できる Strands Agent を作成する

    Args:
        model: Agent が利用する BedrockModel
        tools: Agent が利用できる MCP Tool の一覧

    Returns:
        Agent: 初期化済みの Strands Agent
    """

    return Agent(
        model=model,
        tools=tools,
        system_prompt=get_system_prompt(),
        callback_handler=None,
    )
