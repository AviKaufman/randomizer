import argparse
import contextlib
import io
import string
import unittest

import random_string


class FakeInput:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        return next(self.responses)


class RandomStringTests(unittest.TestCase):
    def build_chars(self, *argv: str) -> str:
        args, parser = random_string.parse_args(list(argv))
        return random_string.build_charset(args, parser)

    def resolve(self, argv, responses):
        args, parser = random_string.parse_args(list(argv))
        input_func = FakeInput(responses)
        random_string.resolve_interactive_args(args, parser, input_func)
        return args, parser, input_func.prompts

    def test_default_uses_letters_and_digits(self):
        chars = self.build_chars()

        self.assertEqual(chars, string.ascii_letters + string.digits)

    def test_numbers_preset_uses_only_digits(self):
        chars = self.build_chars("--numbers")

        self.assertEqual(chars, string.digits)

    def test_count_flag_is_removed(self):
        for flag in ("-c", "--count"):
            with self.subTest(flag=flag):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit):
                        random_string.parse_args([flag, "12"])

    def test_length_is_required_interactively(self):
        with contextlib.redirect_stderr(io.StringIO()):
            args, _parser, prompts = self.resolve([], ["", "7"])

        self.assertEqual(args.final_length, 7)
        self.assertEqual(prompts, ["Length: ", "Length: "])

    def test_delimiter_and_frequency_are_prompted(self):
        args, _parser, prompts = self.resolve(["-d", "-f"], ["12", "-", "3"])

        self.assertEqual(args.final_length, 12)
        self.assertEqual(args.delimiter, "-")
        self.assertEqual(args.frequency, 3)
        self.assertEqual(prompts, ["Length: ", "Delimiter: ", "Delimiter frequency: "])

    def test_combined_delimiter_frequency_flags_prompt(self):
        args, _parser, prompts = self.resolve(["-df"], ["12", "/", "2"])

        self.assertEqual(args.delimiter, "/")
        self.assertEqual(args.frequency, 2)
        self.assertEqual(prompts, ["Length: ", "Delimiter: ", "Delimiter frequency: "])

    def test_exclusive_set_is_prompted_and_overrides_default(self):
        args, parser, prompts = self.resolve(["-e"], ["12", "abc123"])
        chars = random_string.build_charset(args, parser)

        self.assertEqual(chars, "abc123")
        self.assertEqual(prompts, ["Length: ", "Exclusive character set: "])

    def test_exclusive_cannot_be_combined_with_preset(self):
        with contextlib.redirect_stderr(io.StringIO()):
            args, parser, _prompts = self.resolve(["--exclusive", "--numbers"], ["12", "abc"])
            with self.assertRaises(SystemExit):
                random_string.build_charset(args, parser)

    def test_remove_delimiter_removes_each_delimiter_character(self):
        args, parser, _prompts = self.resolve(
            ["--keyboard", "--delimiter", "--remove-delimiter"], ["12", "-:"]
        )
        chars = random_string.build_charset(args, parser)

        self.assertNotIn("-", chars)
        self.assertNotIn(":", chars)
        self.assertIn("_", chars)

    def test_uppercase_mode_converts_letters(self):
        chars = self.build_chars("--letters", "--uppercase")

        self.assertEqual(chars, string.ascii_uppercase)

    def test_lowercase_mode_converts_letters(self):
        chars = self.build_chars("--letters", "--lowercase")

        self.assertEqual(chars, string.ascii_lowercase)

    def test_add_delimiter_groups_without_trailing_delimiter(self):
        output = random_string.add_delimiter("abcdefghijkl", "-", 4)

        self.assertEqual(output, "abcd-efgh-ijkl")

    def test_generated_string_length_and_charset(self):
        chars = "ab"
        output = random_string.generate_random_string(32, chars)

        self.assertEqual(len(output), 32)
        self.assertTrue(set(output) <= set(chars))

    def test_positive_int_rejects_zero(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            random_string.positive_int("0")


if __name__ == "__main__":
    unittest.main()
