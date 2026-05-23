import json
import tempfile
import unittest
from pathlib import Path

from glyphguard.core.command_parser import CommandParser

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CommandParserTests(unittest.TestCase):
    def test_exact_command_sequence_matches(self) -> None:
        parser = CommandParser({"\U0001f600\U0001f525\U0001f600": "show_popup"})

        self.assertEqual(parser.match("\U0001f600\U0001f525\U0001f600"), "show_popup")

    def test_near_match_is_rejected(self) -> None:
        parser = CommandParser({"\U0001f600\U0001f525\U0001f600": "show_popup"})

        self.assertIsNone(parser.match("\U0001f600\U0001f525"))
        self.assertIsNone(parser.match("\U0001f600\U0001f525\U0001f525"))

    def test_random_emoji_is_rejected(self) -> None:
        parser = CommandParser({"\U0001f600\U0001f525\U0001f600": "show_popup"})

        self.assertIsNone(parser.match("\U0001f642\U0001f642\U0001f642"))

    def test_missing_config_returns_empty_parser(self) -> None:
        with self.assertLogs("glyphguard.core.command_parser", level="WARNING"):
            parser = CommandParser.from_json(Path("missing-commands.json"))

        self.assertIsNone(parser.match("\U0001f600\U0001f525\U0001f600"))

    def test_invalid_config_returns_empty_parser(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "commands.json"
            config_path.write_text("{bad json", encoding="utf-8")

            with self.assertLogs("glyphguard.core.command_parser", level="ERROR"):
                parser = CommandParser.from_json(config_path)

        self.assertIsNone(parser.match("\U0001f600\U0001f525\U0001f600"))

    def test_json_config_loads_commands(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "commands.json"
            config_path.write_text(
                json.dumps({"\U0001f600\U0001f525\U0001f600": "show_popup"}),
                encoding="utf-8",
            )

            parser = CommandParser.from_json(config_path)

        self.assertEqual(parser.match("\U0001f600\U0001f525\U0001f600"), "show_popup")

    def test_json_config_loads_structured_commands(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "commands.json"
            config_path.write_text(
                json.dumps(
                    {
                        "\U0001f600\U0001f525\U0001f600": {
                            "action": "show_popup",
                            "permission_required": True,
                            "description": "Show a popup.",
                        }
                    }
                ),
                encoding="utf-8",
            )

            parser = CommandParser.from_json(config_path)

        definition = parser.match_definition("\U0001f600\U0001f525\U0001f600")
        self.assertEqual(definition.action, "show_popup")
        self.assertTrue(definition.permission_required)
        self.assertEqual(definition.description, "Show a popup.")

    def test_bundled_config_loads_default_commands(self) -> None:
        parser = CommandParser.from_json(PROJECT_ROOT / "config" / "commands.json")

        self.assertEqual(parser.match("\U0001f600\U0001f525\U0001f600"), "show_popup")
        self.assertEqual(parser.match("\U0001f4ac\U0001f4ac\U0001f4ac"), "append_system_message")
        self.assertEqual(parser.match("\U0001f7e6\u2b1b\U0001f7e6"), "change_theme")
        self.assertEqual(parser.match("\U0001f319\U0001f319\U0001f319"), "clear_chat")
        self.assertEqual(parser.match("\u274c\u274c\u274c"), "close_app")


if __name__ == "__main__":
    unittest.main()
