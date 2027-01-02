"""Prepare data for ReLay training and evaluation."""

import argparse

from .corpus import prepare
from .generation import sft
from .training import download

COMMANDS = {
    "download": download.main,
    "prepare": prepare.main,
    "generate": sft.generate_main,
    "mine": sft.mine_main,
}


def main():
    parser = argparse.ArgumentParser(prog="python -m data", description=__doc__)
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("options", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    return COMMANDS[args.command](args.options)


if __name__ == "__main__":
    raise SystemExit(main())
