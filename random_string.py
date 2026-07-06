#!/usr/bin/env python3
"""Generate random strings from sensible character sets."""

from __future__ import annotations

import argparse
import secrets
import string
import sys


DEFAULT_FREQUENCY = 4
DEFAULT_CHARSET = string.ascii_letters + string.digits
KEYBOARD_CHARSET = string.ascii_letters + string.digits + string.punctuation + " "


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc

    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return parsed


def unique_chars(chars: str) -> str:
    seen: set[str] = set()
    output: list[str] = []

    for char in chars:
        if char in seen:
            continue
        seen.add(char)
        output.append(char)

    return "".join(output)


def apply_case_mode(chars: str, case_mode: str) -> str:
    if case_mode == "upper":
        return unique_chars(chars.upper())
    if case_mode == "lower":
        return unique_chars(chars.lower())
    return unique_chars(chars)


def build_charset(args: argparse.Namespace, parser: argparse.ArgumentParser) -> str:
    presets_used = any((args.letters, args.numbers, args.punctuation, args.keyboard))

    if args.exclusive and presets_used:
        parser.error("--exclusive cannot be combined with preset character-set flags")

    if args.exclusive:
        chars = args.exclusive
    else:
        parts: list[str] = []
        if args.letters:
            parts.append(string.ascii_letters)
        if args.numbers:
            parts.append(string.digits)
        if args.punctuation:
            parts.append(string.punctuation)
        if args.keyboard:
            parts.append(KEYBOARD_CHARSET)

        chars = "".join(parts) if parts else DEFAULT_CHARSET

    chars = apply_case_mode(chars, args.case_mode)

    if args.remove_delimiter and args.delimiter:
        delimiter_chars = set(args.delimiter)
        chars = "".join(char for char in chars if char not in delimiter_chars)

    if not chars:
        parser.error("the final character set is empty")

    return chars


def generate_random_string(length: int, chars: str) -> str:
    return "".join(secrets.choice(chars) for _ in range(length))


def add_delimiter(raw: str, delimiter: str, frequency: int) -> str:
    if not delimiter:
        return raw
    return delimiter.join(raw[index : index + frequency] for index in range(0, len(raw), frequency))


def prompt_positive_int(
    prompt: str,
    parser: argparse.ArgumentParser,
    input_func=input,
) -> int:
    while True:
        try:
            value = input_func(prompt)
        except EOFError:
            parser.error(f"{prompt.rstrip(': ')} is required")

        try:
            return positive_int(value)
        except argparse.ArgumentTypeError as exc:
            print(f"{prompt.rstrip(': ')} {exc}", file=sys.stderr)


def prompt_required_text(
    prompt: str,
    parser: argparse.ArgumentParser,
    input_func=input,
) -> str:
    while True:
        try:
            value = input_func(prompt)
        except EOFError:
            parser.error(f"{prompt.rstrip(': ')} is required")

        if value != "":
            return value

        print(f"{prompt.rstrip(': ')} is required", file=sys.stderr)


def resolve_interactive_args(
    args: argparse.Namespace,
    parser: argparse.ArgumentParser,
    input_func=input,
) -> argparse.Namespace:
    args.final_length = prompt_positive_int("Length: ", parser, input_func)

    if args.prompt_exclusive:
        args.exclusive = prompt_required_text("Exclusive character set: ", parser, input_func)

    if args.prompt_delimiter:
        args.delimiter = prompt_required_text("Delimiter: ", parser, input_func)

    if args.prompt_frequency:
        args.frequency = prompt_positive_int("Delimiter frequency: ", parser, input_func)

    return args


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a random string. The required length is prompted interactively. "
            "Flags that need values prompt for them after launch."
        ),
        epilog=(
            "Examples: -d prompts for a delimiter, -f prompts for delimiter "
            "frequency, -e prompts for an exclusive character set, and -df "
            "prompts for both delimiter settings."
        ),
    )

    parser.add_argument(
        "-e",
        "--exclusive",
        dest="prompt_exclusive",
        action="store_true",
        help="prompt for an exclusive character set before case conversion and delimiter removal",
    )
    parser.add_argument(
        "-d",
        "--delimiter",
        dest="prompt_delimiter",
        action="store_true",
        help="prompt for text to insert between generated groups",
    )
    parser.add_argument(
        "-f",
        "--frequency",
        dest="prompt_frequency",
        action="store_true",
        help=(
            "prompt for how many generated characters appear between delimiters; "
            f"default without this flag: {DEFAULT_FREQUENCY}"
        ),
    )
    parser.add_argument(
        "-r",
        "--remove-delimiter",
        action="store_true",
        help="remove delimiter characters from the generation set",
    )

    presets = parser.add_argument_group("preset character sets")
    presets.add_argument("-a", "--letters", action="store_true", help="use letters only")
    presets.add_argument("-n", "--numbers", action="store_true", help="use digits only")
    presets.add_argument("-p", "--punctuation", action="store_true", help="use punctuation only")
    presets.add_argument(
        "-k",
        "--keyboard",
        action="store_true",
        help="use letters, digits, punctuation, and space",
    )

    case_group = parser.add_mutually_exclusive_group()
    case_group.add_argument(
        "-U",
        "--uppercase",
        action="store_const",
        const="upper",
        dest="case_mode",
        help="convert letters in the character set to uppercase",
    )
    case_group.add_argument(
        "-L",
        "--lowercase",
        action="store_const",
        const="lower",
        dest="case_mode",
        help="convert letters in the character set to lowercase",
    )
    case_group.add_argument(
        "-M",
        "--mixed-case",
        action="store_const",
        const="mixed",
        dest="case_mode",
        help="keep mixed-case letters; this is the default",
    )
    parser.set_defaults(
        case_mode="mixed",
        delimiter="",
        exclusive=None,
        frequency=DEFAULT_FREQUENCY,
    )

    return parser


def parse_args(argv: list[str] | None = None) -> tuple[argparse.Namespace, argparse.ArgumentParser]:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args, parser


def main(argv: list[str] | None = None) -> int:
    args, parser = parse_args(argv)
    resolve_interactive_args(args, parser)
    chars = build_charset(args, parser)
    raw = generate_random_string(args.final_length, chars)
    print(add_delimiter(raw, args.delimiter, args.frequency))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
