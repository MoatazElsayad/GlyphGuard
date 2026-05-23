from __future__ import annotations

from glyphguard.actions.base import ActionContext, ActionResult


class CloseAppAction:
    def execute(self, context: ActionContext) -> ActionResult:
        context.append_system_message("Close command accepted.")
        context.close_app()
        return ActionResult(success=True, message="Application closing.")
