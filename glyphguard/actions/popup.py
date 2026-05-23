from __future__ import annotations

from glyphguard.actions.base import ActionContext, ActionResult


class ShowPopupAction:
    def execute(self, context: ActionContext) -> ActionResult:
        context.show_popup("GlyphGuard", "Popup command triggered.")
        return ActionResult(success=True, message="Popup shown.")
