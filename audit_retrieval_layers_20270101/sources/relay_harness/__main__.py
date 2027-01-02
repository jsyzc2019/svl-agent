"""Interactive ReLay Harness."""

import argparse
import sys
from contextlib import closing

from utils.artifacts.hub import RL300

from . import ReLayHarness
from .chat.session import PromptError
from .chat.vllm_backend import LiveReader


def main():
    parser = argparse.ArgumentParser(
        prog="python -m relay_harness", description="Chat with ReLay-LM across context windows"
    )
    parser.add_argument("--export", default=RL300, help=f"Local export directory (default {RL300})")
    parser.add_argument(
        "--tp", "--tensor-parallel-size", type=int, default=1, help="GPUs for one reader (default 1)"
    )
    parser.add_argument(
        "--window-tokens",
        type=int,
        default=32768,
        help="Archive after this many content tokens (default 32768)",
    )
    parser.add_argument(
        "--max-new-tokens", type=int, default=4096, help="Maximum reply tokens per turn (default 4096)"
    )
    args = parser.parse_args()
    try:
        LiveReader.validate_window(args.window_tokens, args.tp)
    except ValueError as exc:
        parser.error(str(exc))
    if not 0 < args.max_new_tokens < LiveReader.max_model_len:
        parser.error(f"--max-new-tokens must be positive and below {LiveReader.max_model_len}")
    chat = ReLayHarness.from_pretrained(
        args.export, window_tokens=args.window_tokens, tensor_parallel_size=args.tp
    )
    with closing(chat):
        print("Enter a question, /new to reset, or /quit to exit.")
        while True:
            try:
                question = input("You> ").strip()
            except EOFError:
                break
            if question == "/quit":
                break
            if question == "/new":
                chat.reset()
            elif question:
                try:
                    print("ReLay>", chat.ask(question, max_new_tokens=args.max_new_tokens))
                except PromptError as exc:
                    print(exc, file=sys.stderr)


if __name__ == "__main__":
    main()
