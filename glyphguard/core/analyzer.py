from __future__ import annotations

from dataclasses import dataclass
import unicodedata

RISK_LOW = "LOW"
RISK_MEDIUM = "MEDIUM"
RISK_HIGH = "HIGH"


ZERO_WIDTH_NAMES = {
    "\u200b": "ZERO WIDTH SPACE",
    "\u200c": "ZERO WIDTH NON-JOINER",
    "\u200d": "ZERO WIDTH JOINER",
    "\u2060": "WORD JOINER",
    "\ufeff": "ZERO WIDTH NO-BREAK SPACE",
}

BIDI_CONTROL_RANGES = (
    range(0x202A, 0x202F),
    range(0x2066, 0x206A),
)

VARIATION_SELECTOR_RANGES = (
    range(0xFE00, 0xFE10),
    range(0xE0100, 0xE01F0),
)

SCRIPT_KEYWORDS = {
    "LATIN",
    "CYRILLIC",
    "GREEK",
    "HEBREW",
    "ARABIC",
    "DEVANAGARI",
    "HIRAGANA",
    "KATAKANA",
    "HANGUL",
    "CJK",
}

HIDDEN_MARKERS = {
    "\u200b": "[ZWSP]",
    "\u200c": "[ZWNJ]",
    "\u200d": "[ZWJ]",
    "\u2060": "[WORD-JOINER]",
    "\ufeff": "[BOM]",
    "\u202a": "[LRE]",
    "\u202b": "[RLE]",
    "\u202c": "[PDF]",
    "\u202d": "[LRO]",
    "\u202e": "[RLO]",
    "\u2066": "[LRI]",
    "\u2067": "[RLI]",
    "\u2068": "[FSI]",
    "\u2069": "[PDI]",
    "\u061c": "[ALM]",
}


@dataclass(frozen=True)
class CodePointInfo:
    character: str
    code_point: str
    name: str
    category: str
    visible: str

    def display(self) -> str:
        return f"{self.code_point} {self.visible} {self.name} [{self.category}]"


@dataclass(frozen=True)
class SuspiciousCharacter:
    character: str
    code_point: str
    name: str
    reason: str
    threat_category: str

    def display(self) -> str:
        return f"{self.code_point} {self.name} - {self.reason}"


@dataclass(frozen=True)
class AnalyzerReport:
    raw_text: str
    normalized_text: str
    normalized_nfc: str
    normalized_nfkc: str
    emoji_sequence: str
    code_points: list[CodePointInfo]
    suspicious_characters: list[SuspiciousCharacter]
    hidden_visualization: str
    threat_categories: list[str]
    risk_level: str
    scripts: list[str]

    @property
    def detected_emojis(self) -> list[str]:
        return list(self.emoji_sequence)

    @property
    def is_command_candidate(self) -> bool:
        return bool(self.emoji_sequence)


class UnicodeAnalyzer:
    def analyze(self, text: str) -> AnalyzerReport:
        normalized_nfc = unicodedata.normalize("NFC", text)
        normalized_nfkc = unicodedata.normalize("NFKC", text)
        code_points = [self.describe_character(character) for character in text]
        suspicious = [
            issue
            for character in text
            if (issue := self.detect_suspicious_character(character)) is not None
        ]
        emoji_sequence = "".join(
            character for character in text if self.is_visible_emoji_like(character)
        )
        scripts = self.detect_scripts(text)
        threat_categories = self.classify_threats(
            text=text,
            suspicious_characters=suspicious,
            scripts=scripts,
            normalized_nfc=normalized_nfc,
            normalized_nfkc=normalized_nfkc,
        )

        return AnalyzerReport(
            raw_text=text,
            normalized_text=normalized_nfkc,
            normalized_nfc=normalized_nfc,
            normalized_nfkc=normalized_nfkc,
            emoji_sequence=emoji_sequence,
            code_points=code_points,
            suspicious_characters=suspicious,
            hidden_visualization=self.visualize_hidden_characters(text),
            threat_categories=threat_categories,
            risk_level=self.calculate_risk_level(threat_categories),
            scripts=scripts,
        )

    @staticmethod
    def normalize(text: str) -> str:
        return unicodedata.normalize("NFKC", text)

    @staticmethod
    def describe_character(character: str) -> CodePointInfo:
        code = ord(character)
        name = unicodedata.name(character, "<unnamed>")
        category = unicodedata.category(character)
        visible = character if character.isprintable() and category not in {"Cf", "Cc"} else repr(character)

        return CodePointInfo(
            character=character,
            code_point=f"U+{code:04X}",
            name=name,
            category=category,
            visible=visible,
        )

    @staticmethod
    def is_visible_emoji_like(character: str) -> bool:
        code = ord(character)

        return (
            0x1F000 <= code <= 0x1FAFF
            or 0x2600 <= code <= 0x27BF
            or 0x2B00 <= code <= 0x2BFF
            or 0x2300 <= code <= 0x23FF
        )

    @staticmethod
    def detect_suspicious_character(character: str) -> SuspiciousCharacter | None:
        code = ord(character)
        code_point = f"U+{code:04X}"
        name = unicodedata.name(character, "<unnamed>")
        category = unicodedata.category(character)

        if character in ZERO_WIDTH_NAMES:
            return SuspiciousCharacter(
                character,
                code_point,
                ZERO_WIDTH_NAMES[character],
                "zero-width character",
                "zero_width",
            )

        if any(code in control_range for control_range in BIDI_CONTROL_RANGES) or code == 0x061C:
            return SuspiciousCharacter(
                character,
                code_point,
                name,
                "bidirectional text control",
                "bidi_control",
            )

        if any(code in selector_range for selector_range in VARIATION_SELECTOR_RANGES):
            return SuspiciousCharacter(
                character,
                code_point,
                name,
                "variation selector",
                "variation_selector",
            )

        if category in {"Cf", "Cc"} and character not in {"\n", "\r", "\t"}:
            return SuspiciousCharacter(
                character,
                code_point,
                name,
                "format/control character",
                "hidden_content",
            )

        return None

    @staticmethod
    def visualize_hidden_characters(text: str) -> str:
        visible_parts: list[str] = []
        for character in text:
            marker = HIDDEN_MARKERS.get(character)
            if marker:
                visible_parts.append(marker)
                continue

            code = ord(character)
            category = unicodedata.category(character)
            if any(code in selector_range for selector_range in VARIATION_SELECTOR_RANGES):
                visible_parts.append(f"[VS-{code:04X}]")
            elif category in {"Cf", "Cc"} and character not in {"\n", "\r", "\t"}:
                visible_parts.append(f"[{unicodedata.name(character, 'CONTROL')}]")
            else:
                visible_parts.append(character)
        return "".join(visible_parts)

    @staticmethod
    def detect_scripts(text: str) -> list[str]:
        scripts: set[str] = set()
        for character in text:
            if not character.isalpha():
                continue
            name = unicodedata.name(character, "")
            for script in SCRIPT_KEYWORDS:
                if script in name:
                    scripts.add(script)
                    break
        return sorted(scripts)

    @staticmethod
    def classify_threats(
        *,
        text: str,
        suspicious_characters: list[SuspiciousCharacter],
        scripts: list[str],
        normalized_nfc: str,
        normalized_nfkc: str,
    ) -> list[str]:
        categories = {issue.threat_category for issue in suspicious_characters}

        if any(issue.threat_category in {"zero_width", "bidi_control", "hidden_content"} for issue in suspicious_characters):
            categories.add("hidden_content")

        if len(scripts) > 1:
            categories.add("mixed_script")
            categories.add("spoof_risk")

        if normalized_nfc != normalized_nfkc and text != normalized_nfkc:
            categories.add("spoof_risk")

        return sorted(categories)

    @staticmethod
    def calculate_risk_level(threat_categories: list[str]) -> str:
        categories = set(threat_categories)
        if categories & {"bidi_control", "hidden_content", "mixed_script"}:
            return RISK_HIGH
        if categories & {"zero_width", "spoof_risk", "variation_selector"}:
            return RISK_MEDIUM
        return RISK_LOW
