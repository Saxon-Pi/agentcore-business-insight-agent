"""
AI Business Insight Agent で利用する
Strands Agent の生成処理を提供するモジュール
"""

import os

from strands import Agent
from strands.models import BedrockModel

from prompt import get_system_prompt


def create_agent() -> Agent:
    """
    Strands Agent を生成して返却する

    環境変数から AWSリージョンと Bedrock のモデルID を取得し
    System Prompt を設定した Agent を作成する

    Returns:
        Agent: 初期化済みの Strands Agent
    """

    aws_region = os.getenv("AWS_REGION", "ap-northeast-1")
    model_id = os.getenv(
        "BEDROCK_MODEL_ID",
        "global.anthropic.claude-sonnet-4-6",
    )

    model = BedrockModel(
        model_id=model_id,
        region_name=aws_region,
        temperature=0.2,
        max_tokens=2048,
    )

    return Agent(
        model=model,
        system_prompt=get_system_prompt(),
        callback_handler=None,
    )
