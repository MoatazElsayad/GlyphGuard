import tkinter as tk
import unittest

from glyphguard.core.permissions import PermissionDecision
from glyphguard.gui.app_window import AppWindow


class GuiSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            self.app = AppWindow()
        except tk.TclError as exc:
            self.skipTest(f"Tkinter display unavailable: {exc}")
        self.app.show_popup = lambda title, message: self.app.append_system_message(
            f"Popup smoke: {title} - {message}"
        )
        self.app.request_permission = lambda command, report: PermissionDecision(
            True,
            "test_allow",
            "Approved by GUI smoke test.",
        )

    def tearDown(self) -> None:
        if hasattr(self, "app"):
            try:
                self.app.root.destroy()
            except tk.TclError:
                pass

    def test_window_creates_major_regions(self) -> None:
        self.assertIsNotNone(self.app.sidebar)
        self.assertIsNotNone(self.app.transcript)
        self.assertIsNotNone(self.app.composer)
        self.assertIsNotNone(self.app.inspector)

    def test_sending_normal_text_creates_clean_message(self) -> None:
        self.app.send_message("hello")

        message = self.app.history[-1]
        self.assertEqual(message.raw_text, "hello")
        self.assertEqual(message.analysis_status, "clean")
        self.assertIn(message.message_id, self.app.transcript.message_widgets)

    def test_sending_suspicious_text_updates_inspector(self) -> None:
        self.app.send_message("hidden\u200bmark")

        message = self.app.history[-1]
        summary = self.app.inspector.summary_text.get("1.0", "end-1c")
        self.assertEqual(message.analysis_status, "suspicious")
        self.assertIn("Suspicious characters: 1", summary)
        self.assertIn("Risk level: HIGH", summary)

    def test_system_command_appends_system_message(self) -> None:
        self.app.send_message("\U0001f4ac\U0001f4ac\U0001f4ac")

        self.assertEqual(self.app.history[-1].kind, "system")

    def test_theme_command_changes_theme(self) -> None:
        original = self.app.theme_name

        self.app.send_message("\U0001f7e6\u2b1b\U0001f7e6")

        self.assertNotEqual(self.app.theme_name, original)

    def test_clear_and_reset_do_not_crash(self) -> None:
        self.app.send_message("hello")
        self.app.clear_chat()
        self.app.reset_view()

        self.assertEqual(self.app.messages_by_conversation[self.app.selected_conversation_id], [])


if __name__ == "__main__":
    unittest.main()
