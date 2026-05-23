import unittest

from glyphguard.core.message import Message


class MessageTests(unittest.TestCase):
    def test_clean_message_status(self) -> None:
        message = Message.from_raw(sender="You", raw_text="hello")

        self.assertEqual(message.analysis_status, "clean")
        self.assertEqual(message.kind, "user")
        self.assertTrue(message.message_id)

    def test_suspicious_message_status(self) -> None:
        message = Message.from_raw(
            sender="You",
            raw_text="hidden",
            suspicious_characters=["U+200B ZERO WIDTH SPACE - zero-width character"],
        )

        self.assertEqual(message.analysis_status, "suspicious")

    def test_command_message_status(self) -> None:
        message = Message.from_raw(
            sender="You",
            raw_text="\U0001f600\U0001f525\U0001f600",
            triggered_command="show_popup",
        )

        self.assertEqual(message.analysis_status, "command")

    def test_system_message_factory(self) -> None:
        message = Message.system("GlyphGuard ready.", conversation_id="unicode-lab")

        self.assertEqual(message.kind, "system")
        self.assertEqual(message.sender, "System")
        self.assertEqual(message.conversation_id, "unicode-lab")
        self.assertEqual(message.analysis_status, "clean")


if __name__ == "__main__":
    unittest.main()
