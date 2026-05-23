from __future__ import annotations

from glyphguard.actions.base import ActionContext, ActionResult


class ChangeThemeAction:
    def execute(self, context: ActionContext) -> ActionResult:
        theme_name = context.toggle_theme()
        return ActionResult(success=True, message=f"Theme changed to {theme_name}.")
