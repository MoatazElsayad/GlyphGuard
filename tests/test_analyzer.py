import unittest

from glyphguard.core.analyzer import UnicodeAnalyzer


class UnicodeAnalyzerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.analyzer = UnicodeAnalyzer()

    def test_ascii_text_is_preserved_by_normalization(self) -> None:
        report = self.analyzer.analyze("hello GlyphGuard")

        self.assertEqual(report.normalized_text, "hello GlyphGuard")
        self.assertEqual(report.normalized_nfc, "hello GlyphGuard")
        self.assertEqual(report.normalized_nfkc, "hello GlyphGuard")
        self.assertEqual(report.emoji_sequence, "")
        self.assertEqual(report.suspicious_characters, [])
        self.assertEqual(report.risk_level, "LOW")

    def test_full_width_text_normalizes(self) -> None:
        report = self.analyzer.analyze("\uff28\uff45\uff4c\uff4c\uff4f")

        self.assertEqual(report.normalized_text, "Hello")

    def test_configured_emoji_sequence_is_extracted(self) -> None:
        report = self.analyzer.analyze("run \U0001f600\U0001f525\U0001f600 now")

        self.assertEqual(report.emoji_sequence, "\U0001f600\U0001f525\U0001f600")
        self.assertTrue(report.is_command_candidate)

    def test_zero_width_and_bidi_controls_are_flagged(self) -> None:
        report = self.analyzer.analyze("a\u200bb\u202ec")
        reasons = [issue.reason for issue in report.suspicious_characters]

        self.assertIn("zero-width character", reasons)
        self.assertIn("bidirectional text control", reasons)
        self.assertEqual(report.hidden_visualization, "a[ZWSP]b[RLO]c")
        self.assertEqual(report.risk_level, "HIGH")
        self.assertIn("hidden_content", report.threat_categories)

    def test_variation_selector_is_flagged_but_not_extracted(self) -> None:
        report = self.analyzer.analyze("\u2764\ufe0f")

        self.assertEqual(report.emoji_sequence, "\u2764")
        self.assertEqual(report.suspicious_characters[0].reason, "variation selector")
        self.assertIn("variation_selector", report.threat_categories)

    def test_mixed_script_text_is_spoof_risk(self) -> None:
        report = self.analyzer.analyze("p\u0430ypal")

        self.assertEqual(report.risk_level, "HIGH")
        self.assertIn("mixed_script", report.threat_categories)
        self.assertIn("spoof_risk", report.threat_categories)


if __name__ == "__main__":
    unittest.main()
