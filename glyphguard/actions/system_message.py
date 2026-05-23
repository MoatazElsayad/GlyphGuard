from __future__ import annotations

from glyphguard.actions.base import ActionContext, ActionResult


class AppendSystemMessageAction:
    def execute(self, context: ActionContext) -> ActionResult:
        context.append_system_message("System command triggered from approved emoji sequence.")
        return ActionResult(success=True, message="System message appended.")
