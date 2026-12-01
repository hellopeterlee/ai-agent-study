"""LangChain 入门练习的命令行入口。

建议按顺序运行每一个步骤：

    uv run python main.py --step 1
    uv run python main.py --step 2
    uv run python main.py --step 3
    uv run python main.py --step 4
    uv run python main.py --step 5
    uv run python main.py --step 6
    uv run python main.py --step 7
    uv run python main.py --step 8
    uv run python main.py --step 9
    uv run python main.py --step 10
    uv run python main.py --step 11
    uv run python main.py --step 12
    uv run python main.py --step 13
    uv run python main.py --step 14
    uv run python main.py --step 15
    uv run python main.py --step 16
    uv run python main.py --step 17
    uv run python main.py --step 18
    uv run python main.py --step 19
    uv run python main.py --step 20
    uv run python main.py --step 21
    uv run python main.py --step 22
    uv run python main.py --step 23
    uv run python main.py --step 24
    uv run python main.py --step 25
    uv run python main.py --step 26
    uv run python main.py --step 27
    uv run python main.py --step 28
    uv run python main.py --step 29
    uv run python main.py --step 30
    uv run python main.py --step 31
    uv run python main.py --step 32
    uv run python main.py --step 33
    uv run python main.py --step 34
    uv run python main.py --step 35
    uv run python main.py --step 36
    uv run python main.py --step 37
    uv run python main.py --step 38
    uv run python main.py --step 39
    uv run python main.py --step 40
    uv run python main.py --step 41
    uv run python main.py --step 42
    uv run python main.py --step 43
    uv run python main.py --step 44
    uv run python main.py --step 45
    uv run python main.py --step 46
    uv run python main.py --step 47
    uv run python main.py --step 48
    uv run python main.py --step 49
    uv run python main.py --step 50
    uv run python main.py --step 51
    uv run python main.py --step 52
    uv run python main.py --step 53
    uv run python main.py --step 54
    uv run python main.py --step 55
    uv run python main.py --step 56
    uv run python main.py --step 57
    uv run python main.py --step 58
    uv run python main.py --step 59
    uv run python main.py --step 60
    uv run python main.py --step 61
    uv run python main.py --step 62
    uv run python main.py --step 63
    uv run python main.py --step 64
    uv run python main.py --step 65
    uv run python main.py --step 66
    uv run python main.py --step 67
    uv run python main.py --step 68
    uv run python main.py --step 69
    uv run python main.py --step 70
    uv run python main.py --step 71
    uv run python main.py --step 72
    uv run python main.py --step 73
    uv run python main.py --step 74
    uv run python main.py --step 75

每一步都复用同一个模型配置，但只引入一个新的 LangChain 概念。
"""

from argparse import ArgumentParser

from chat_model import create_model
from lessons import STEPS
from schemas import SyncChatRequest


def parse_args():
    parser = ArgumentParser(description="LangChain 入门练习：一次学习一个概念")
    parser.add_argument(
        "--step",
        choices=[*STEPS, "all"],
        default="1",
        help="要运行的步骤，默认是 1；使用 all 顺序运行全部步骤",
    )
    parser.add_argument(
        "--question",
        default="给我讲一个和程序员有关的笑话",
        help="发送给模型的问题",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    request = SyncChatRequest(question=args.question)
    model = create_model()

    steps = STEPS.values() if args.step == "all" else [STEPS[args.step]]
    for step in steps:
        step(model, request)


if __name__ == "__main__":
    main()
