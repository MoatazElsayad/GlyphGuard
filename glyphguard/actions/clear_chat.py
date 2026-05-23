from __future__ import annotations

from glyphguard.actions.base import ActionContext, ActionResult


class ClearChatAction:
    def execute(self, context: ActionContext) -> ActionResult:
        context.clear_chat()
        context.append_system_message("Chat cleared by approved command.")
        return ActionResult(success=True, message="Chat cleared.")
