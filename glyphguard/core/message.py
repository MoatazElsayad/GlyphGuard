from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Message:
    sender: str
    text: str
    timestamp: datetime
    raw_text: str
    normalized_text: str = ""
    detected_emojis: list[str] = field(default_factory=list)
    suspicious_characters: list[str] = field(default_factory=list)
    triggered_command: str | None = None

    @classmethod
    def from_raw(
        cls,
        *,
        sender: str,
        raw_text: str,
        normalized_text: str = "",
        detected_emojis: list[str] | None = None,
        suspicious_characters: list[str] | None = None,
        triggered_command: str | None = None,
    ) -> "Message":
        return cls(
            sender=sender,
            text=normalized_text or raw_text,
            timestamp=datetime.now(),
            raw_text=raw_text,
            normalized_text=normalized_text,
            detected_emojis=detected_emojis or [],
            suspicious_characters=suspicious_characters or [],
            triggered_command=triggered_command,
        )
