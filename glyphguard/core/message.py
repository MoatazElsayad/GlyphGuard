from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4


def resolve_analysis_status(
    *,
    suspicious_characters: list[str] | None = None,
    triggered_command: str | None = None,
) -> str:
    if triggered_command:
        return "command"
    if suspicious_characters:
        return "suspicious"
    return "clean"


@dataclass
class Message:
    sender: str
    text: str
    timestamp: datetime
    raw_text: str
    message_id: str = field(default_factory=lambda: str(uuid4()))
    conversation_id: str = "general"
    kind: str = "user"
    analysis_status: str = "clean"
    risk_level: str = "LOW"
    threat_categories: list[str] = field(default_factory=list)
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
        conversation_id: str = "general",
        kind: str = "user",
        normalized_text: str = "",
        detected_emojis: list[str] | None = None,
        suspicious_characters: list[str] | None = None,
        triggered_command: str | None = None,
        analysis_status: str | None = None,
        risk_level: str = "LOW",
        threat_categories: list[str] | None = None,
    ) -> "Message":
        suspicious = suspicious_characters or []
        status = analysis_status or resolve_analysis_status(
            suspicious_characters=suspicious,
            triggered_command=triggered_command,
        )

        return cls(
            sender=sender,
            text=normalized_text or raw_text,
            timestamp=datetime.now(),
            raw_text=raw_text,
            conversation_id=conversation_id,
            kind=kind,
            analysis_status=status,
            risk_level=risk_level,
            threat_categories=threat_categories or [],
            normalized_text=normalized_text,
            detected_emojis=detected_emojis or [],
            suspicious_characters=suspicious,
            triggered_command=triggered_command,
        )

    @classmethod
    def system(
        cls,
        text: str,
        *,
        conversation_id: str = "general",
        analysis_status: str = "clean",
    ) -> "Message":
        return cls.from_raw(
            sender="System",
            raw_text=text,
            conversation_id=conversation_id,
            kind="system",
            normalized_text=text,
            analysis_status=analysis_status,
            risk_level="LOW",
        )
