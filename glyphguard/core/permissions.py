from __future__ import annotations

from dataclasses import dataclass

from glyphguard.core.command_parser import CommandDefinition


@dataclass(frozen=True)
class PermissionDecision:
    approved: bool
    mode: str
    reason: str = ""


class PermissionValidator:
    def __init__(self) -> None:
        self.always_allowed_actions: set[str] = set()

    def preapproved(self, command: CommandDefinition) -> PermissionDecision | None:
        if not command.permission_required:
            return PermissionDecision(True, "not_required", "Command does not require approval.")
        if command.action in self.always_allowed_actions:
            return PermissionDecision(True, "always_allow", "Action is trusted locally.")
        return None

    def remember_allowed(self, command: CommandDefinition) -> PermissionDecision:
        self.always_allowed_actions.add(command.action)
        return PermissionDecision(True, "always_allow", "Action trusted for this session.")
