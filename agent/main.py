"""
AI Business Insight Agent と CLI でセッションする
"""

import os
import sys

from dotenv import load_dotenv
from strands import Agent
from strands.models import BedrockModel

from prompt import get_system_prompt

DEFAULT_AWS_REGION = "ap-northeast-1"
DEFAULT_MODEL_ID = "global.anthropic.claude-sonnet-4-6"

def create_agent() -> Agent:
    """
    Strands Agent を生成して返却する

    Returns:
        Agent: 初期化済みの Strands Agent
    """

    aws_region = os.getenv("AWS_REGION", DEFAULT_AWS_REGION)
    model_id = os.getenv("BEDROCK_MODEL_ID", DEFAULT_MODEL_ID)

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

def run_cli(agent: Agent) -> None:
    """
    CLI で Agent との対話セッションを開始する

    Args:
        agent (Agent): 利用する Strands Agent
    """

    print("=" * 60)
    print("AI Business Insight Agent")
    print("終了する場合は exit または quit を入力してください。")
    print("=" * 60)

    while True:
        try:
            user_input = input("\nYou > ").strip()

            if not user_input:
                continue

            if user_input.lower() in {"exit", "quit"}:
                print("\nAgent > セッションを終了します。")
                break

            response = agent(user_input)

            print(f"\nAgent > {response}")

        except KeyboardInterrupt:
            print("\n\nAgent > セッションを終了します。")
            break

        except Exception as error:
            print(
                f"\nAgentの実行中にエラーが発生しました: {error}",
                file=sys.stderr,
            )


def main() -> None:
    """
    アプリケーションのエントリーポイント
    """

    load_dotenv()

    try:
        agent = create_agent()
        run_cli(agent)
    except Exception as error:
        print(
            f"Agentの初期化に失敗しました: {error}",
            file=sys.stderr,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
