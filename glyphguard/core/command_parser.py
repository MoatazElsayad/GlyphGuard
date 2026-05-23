from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Mapping

from glyphguard.core.analyzer import AnalyzerReport


LOGGER = logging.getLogger(__name__)


class CommandParser:
    def __init__(self, commands: Mapping[str, str] | None = None) -> None:
        self.commands = dict(commands or {})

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

        commands = {
            sequence: command
            for sequence, command in data.items()
            if isinstance(sequence, str) and isinstance(command, str)
        }
        skipped = len(data) - len(commands)
        if skipped:
            LOGGER.warning("Skipped %s invalid command entries from %s", skipped, command_path)

        return cls(commands)

    def match(self, report_or_sequence: AnalyzerReport | str) -> str | None:
        sequence = (
            report_or_sequence.emoji_sequence
            if isinstance(report_or_sequence, AnalyzerReport)
            else report_or_sequence
        )
        return self.commands.get(sequence)
