from __future__ import annotations

import logging
from collections.abc import Mapping

from glyphguard.actions.base import Action, ActionContext, ActionResult


LOGGER = logging.getLogger(__name__)


class Dispatcher:
    def __init__(self, actions: Mapping[str, Action]) -> None:
        self.actions = dict(actions)

    def dispatch(self, command_name: str | None, context: ActionContext) -> ActionResult | None:
        if not command_name:
            return None

        action = self.actions.get(command_name)
        if action is None:
            LOGGER.warning("Unknown command ignored: %s", command_name)
            return ActionResult(success=False, message=f"Unknown command: {command_name}")

        LOGGER.info("Dispatching command: %s", command_name)
        try:
            return action.execute(context)
        except Exception as exc:
            LOGGER.exception("Action failed for command: %s", command_name)
            return ActionResult(success=False, message=f"{command_name} failed: {exc}")
