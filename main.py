"""Summarize a UTF-8 file or standard input."""

import argparse
import sys
from pathlib import Path

from textSummarizer import MAX_INPUT_LENGTH, summarize


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="Read from stdin when omitted.")
    parser.add_argument("--length", choices=("brief", "balanced", "detailed"), default="balanced")
    parser.add_argument("--bullets", action="store_true", help="Print one sentence per bullet.")
    args = parser.parse_args()

    try:
        if args.file is None:
            text = sys.stdin.read(MAX_INPUT_LENGTH + 1)
        else:
            with args.file.open(encoding="utf-8-sig") as source:
                text = source.read(MAX_INPUT_LENGTH + 1)
        result = summarize(text, args.length)
    except (OSError, UnicodeError, ValueError) as error:
        parser.error(str(error))

    if args.bullets:
        print("\n".join(f"- {sentence}" for sentence in result.sentences))
    else:
        print(result.text)


if __name__ == "__main__":
    main()
