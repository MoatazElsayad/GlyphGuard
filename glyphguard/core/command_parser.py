from __future__ import annotations

from dataclasses import dataclass
import json
import logging
from pathlib import Path
from typing import Any, Mapping

from glyphguard.core.analyzer import AnalyzerReport


LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class CommandDefinition:
    sequence: str
    action: str
    permission_required: bool = True
    description: str = ""


class CommandParser:
    def __init__(self, commands: Mapping[str, str | Mapping[str, Any]] | None = None) -> None:
        self.commands = self._coerce_commands(commands or {})

    @classmethod
    def from_json(cls, path: str | Path) -> "CommandParser":
        command_path = Path(path)
        try:
            with command_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            LOGGER.warning("Command config not found: %s", command_path)
            return cls()
        except json.JSONDecodeError:
            LOGGER.exception("Command config is not valid JSON: %s", command_path)
            return cls()

        if not isinstance(data, dict):
            LOGGER.warning("Command config must contain a JSON object: %s", command_path)
            return cls()

        commands = cls._coerce_commands(data)
        skipped = len(data) - len(commands)
        if skipped:
            LOGGER.warning("Skipped %s invalid command entries from %s", skipped, command_path)

        parser = cls()
        parser.commands = commands
        return parser

    def match(self, report_or_sequence: AnalyzerReport | str) -> str | None:
        definition = self.match_definition(report_or_sequence)
        return definition.action if definition else None

    def match_definition(self, report_or_sequence: AnalyzerReport | str) -> CommandDefinition | None:
        sequence = (
            report_or_sequence.emoji_sequence
            if isinstance(report_or_sequence, AnalyzerReport)
            else report_or_sequence
        )
        return self.commands.get(sequence)

    @staticmethod
    def _coerce_commands(
        commands: Mapping[str, str | Mapping[str, Any]],
    ) -> dict[str, CommandDefinition]:
        definitions: dict[str, CommandDefinition] = {}
        for sequence, payload in commands.items():
            if not isinstance(sequence, str):
                continue
            if isinstance(payload, str):
                definitions[sequence] = CommandDefinition(sequence=sequence, action=payload)
                continue
            if not isinstance(payload, Mapping):
                continue

            action = payload.get("action")
            if not isinstance(action, str):
                continue
            permission_required = payload.get("permission_required", True)
            description = payload.get("description", "")
            definitions[sequence] = CommandDefinition(
                sequence=sequence,
                action=action,
                permission_required=bool(permission_required),
                description=description if isinstance(description, str) else "",
            )
        return definitions
