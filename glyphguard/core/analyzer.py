from __future__ import annotations

from dataclasses import dataclass
import unicodedata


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

    def display(self) -> str:
        return f"{self.code_point} {self.name} - {self.reason}"


@dataclass(frozen=True)
class AnalyzerReport:
    raw_text: str
    normalized_text: str
    emoji_sequence: str
    code_points: list[CodePointInfo]
    suspicious_characters: list[SuspiciousCharacter]

    @property
    def detected_emojis(self) -> list[str]:
        return list(self.emoji_sequence)

    @property
    def is_command_candidate(self) -> bool:
        return bool(self.emoji_sequence)


class UnicodeAnalyzer:
    def analyze(self, text: str) -> AnalyzerReport:
        normalized_text = self.normalize(text)
        code_points = [self.describe_character(character) for character in text]
        suspicious = [
            issue
            for character in text
            if (issue := self.detect_suspicious_character(character)) is not None
        ]
        emoji_sequence = "".join(
            character for character in text if self.is_visible_emoji_like(character)
        )

        return AnalyzerReport(
            raw_text=text,
            normalized_text=normalized_text,
            emoji_sequence=emoji_sequence,
            code_points=code_points,
            suspicious_characters=suspicious,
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
            return SuspiciousCharacter(character, code_point, ZERO_WIDTH_NAMES[character], "zero-width character")

        if any(code in control_range for control_range in BIDI_CONTROL_RANGES) or code == 0x061C:
            return SuspiciousCharacter(character, code_point, name, "bidirectional text control")

        if any(code in selector_range for selector_range in VARIATION_SELECTOR_RANGES):
            return SuspiciousCharacter(character, code_point, name, "variation selector")

        if category in {"Cf", "Cc"} and character not in {"\n", "\r", "\t"}:
            return SuspiciousCharacter(character, code_point, name, "format/control character")

        return None
