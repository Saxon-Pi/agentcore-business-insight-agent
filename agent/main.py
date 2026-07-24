"""
AI Business Insight Agent と CLI でセッションする
"""

import os
import sys

from dotenv import load_dotenv
from strands import Agent

from agent_factory import create_agent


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
    ローカルCLI版 Agent エントリーポイント
    """

    load_dotenv()

    agent = create_agent()
    run_cli(agent)


if __name__ == "__main__":
    main()
