from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ActionResult:
    success: bool
    message: str


class ActionContext(Protocol):
    def show_popup(self, title: str, message: str) -> None:
        ...

    def append_system_message(self, message: str) -> None:
        ...

    def toggle_theme(self) -> str:
        ...

    def clear_chat(self) -> None:
        ...

    def close_app(self) -> None:
        ...


class Action(Protocol):
    def execute(self, context: ActionContext) -> ActionResult:
        ...
