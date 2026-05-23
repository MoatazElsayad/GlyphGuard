from __future__ import annotations

from collections.abc import Callable
import tkinter as tk

from glyphguard.core.message import Message
from glyphguard.gui.display import command_accessible_label


STATUS_LABELS = {
    "clean": "Clean",
    "suspicious": "Suspicious",
    "command": "Command",
}


class Transcript(tk.Frame):
    def __init__(self, master: tk.Misc, on_select: Callable[[Message], None]) -> None:
        super().__init__(master)
        self.on_select = on_select
        self.theme: dict[str, str] = {}
        self.message_widgets: dict[str, tk.Frame] = {}
        self.selected_message_id: str | None = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")

        self.scrollbar = tk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.inner = tk.Frame(self.canvas)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.empty_state_label: tk.Label | None = None
        self.empty_state_shell: tk.Frame | None = None
        self.current_canvas_height = 0
        self.has_date_separator = False

    def render_messages(self, messages: list[Message]) -> None:
        for child in self.inner.winfo_children():
            child.destroy()
        self.message_widgets.clear()
        self.empty_state_label = None
        self.empty_state_shell = None
        self.has_date_separator = False

        if not messages:
            self._render_empty_state()
        for message in messages:
            self.add_message(message, scroll=False)
        self.scroll_to_bottom()

    def add_message(self, message: Message, *, scroll: bool = True) -> None:
        if self.empty_state_label is not None:
            if self.empty_state_shell is not None:
                self.empty_state_shell.destroy()
            else:
                self.empty_state_label.destroy()
            self.empty_state_label = None
            self.empty_state_shell = None

        if not self.has_date_separator:
            self._render_date_separator()
            self.has_date_separator = True

        row = tk.Frame(self.inner)
        row.pack(fill=tk.X, padx=22, pady=6)

        alignment = "e" if message.kind == "user" else "w"
        if message.kind == "system":
            alignment = "w"

        bubble = tk.Frame(row, padx=13, pady=10, relief=tk.FLAT)
        bubble.pack(anchor=alignment, fill=tk.NONE)

        content_text = (
            command_accessible_label(message.raw_text)
            if message.analysis_status == "command"
            else message.raw_text
        )

        meta = tk.Label(
            bubble,
            text=f"{message.sender}  {message.timestamp.strftime('%H:%M')}",
            anchor="w",
        )
        meta.pack(anchor="w")

        body = tk.Label(
            bubble,
            text=content_text,
            wraplength=460,
            justify=tk.LEFT,
            anchor="w",
        )
        body.pack(anchor="w", pady=(5, 7))

        status = tk.Label(
            bubble,
            text=STATUS_LABELS.get(message.analysis_status, message.analysis_status.title()),
            anchor="w",
            padx=7,
            pady=2,
        )
        status.pack(anchor="w")

        self.message_widgets[message.message_id] = bubble
        for widget in (row, bubble, meta, body, status):
            widget.bind("<Button-1>", lambda _event, selected=message: self.select_message(selected))

        self._style_message(row, bubble, meta, body, status, message)

        if scroll:
            self.scroll_to_bottom()

    def select_message(self, message: Message) -> None:
        self.selected_message_id = message.message_id
        self.on_select(message)
        self._refresh_selection()

    def clear(self) -> None:
        for child in self.inner.winfo_children():
            child.destroy()
        self.message_widgets.clear()
        self.selected_message_id = None
        self.empty_state_label = None
        self.empty_state_shell = None
        self.has_date_separator = False
        self._render_empty_state()

    def scroll_to_bottom(self) -> None:
        self.update_idletasks()
        self.canvas.yview_moveto(1.0)

    def apply_theme(self, theme: dict[str, str]) -> None:
        self.theme = theme
        self.configure(bg=theme["panel_bg"])
        self.canvas.configure(bg=theme["panel_bg"], bd=0)
        self.inner.configure(bg=theme["panel_bg"])
        self.scrollbar.configure(bg=theme["panel_alt"], troughcolor=theme["panel_bg"])
        if self.empty_state_label is not None:
            self.empty_state_label.configure(bg=theme["panel_bg"], fg=theme["muted_text"])
        if self.empty_state_shell is not None:
            self.empty_state_shell.configure(bg=theme["panel_bg"])
        for row in self.inner.winfo_children():
            row.configure(bg=theme["panel_bg"])
            for child in row.winfo_children():
                if isinstance(child, tk.Label) and child.cget("text") == "Today":
                    child.configure(bg=theme["panel_alt"], fg=theme["muted_text"], font=theme["fonts"]["status"])
        self._refresh_selection()

    def _render_date_separator(self) -> None:
        row = tk.Frame(self.inner)
        row.pack(fill=tk.X, padx=22, pady=(8, 12))
        label = tk.Label(row, text="Today", padx=10, pady=3)
        label.pack(anchor="center")
        if self.theme:
            row.configure(bg=self.theme["panel_bg"])
            label.configure(
                bg=self.theme["panel_alt"],
                fg=self.theme["muted_text"],
                font=self.theme["fonts"]["status"],
            )

    def _render_empty_state(self) -> None:
        self.empty_state_shell = tk.Frame(self.inner)
        self.empty_state_shell.pack(fill=tk.X, expand=True, pady=80)
        self.empty_state_label = tk.Label(
            self.empty_state_shell,
            text="No messages yet\nStart a local Unicode-safe conversation.",
            justify=tk.CENTER,
        )
        self.empty_state_label.pack(anchor="center")
        if self.theme:
            self.empty_state_shell.configure(bg=self.theme["panel_bg"])
            self.empty_state_label.configure(
                bg=self.theme["panel_bg"],
                fg=self.theme["muted_text"],
                font=self.theme["fonts"]["body"],
            )

    def _style_message(
        self,
        row: tk.Frame,
        bubble: tk.Frame,
        meta: tk.Label,
        body: tk.Label,
        status: tk.Label,
        message: Message,
    ) -> None:
        if not self.theme:
            return

        if message.analysis_status == "command":
            bubble_bg = self.theme["command_bg"]
            accent = self.theme["command_accent"]
            status_bg = self.theme["surface"]
        elif message.analysis_status == "suspicious":
            bubble_bg = self.theme["warning_bg"]
            accent = self.theme["warning_accent"]
            status_bg = self.theme["surface"]
        elif message.kind == "system":
            bubble_bg = self.theme["system_bubble"]
            accent = self.theme["muted_text"]
            status_bg = self.theme["panel_alt"]
        else:
            bubble_bg = self.theme["user_bubble"]
            accent = self.theme["clean_accent"]
            status_bg = self.theme["surface"]

        row.configure(bg=self.theme["panel_bg"])
        bubble.configure(bg=bubble_bg, highlightthickness=1, highlightbackground=self.theme["border"])
        meta.configure(bg=bubble_bg, fg=self.theme["muted_text"], font=self.theme["fonts"]["meta"])
        body.configure(
            bg=bubble_bg,
            fg=self.theme["text"],
            font=self.theme["fonts"]["emoji_large"] if message.analysis_status == "command" else self.theme["fonts"]["body"],
        )
        status.configure(bg=status_bg, fg=accent, font=self.theme["fonts"]["status"])

    def _refresh_selection(self) -> None:
        if not self.theme:
            return
        for message_id, widget in self.message_widgets.items():
            selected = message_id == self.selected_message_id
            widget.configure(
                highlightthickness=2 if selected else 1,
                highlightbackground=self.theme["selection"] if selected else self.theme["border"],
            )

    def _on_inner_configure(self, _event: tk.Event) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self._position_inner()

    def _on_canvas_configure(self, event: tk.Event) -> None:
        self.current_canvas_height = event.height
        self.canvas.itemconfigure(self.canvas_window, width=event.width)
        self._position_inner()

    def _position_inner(self) -> None:
        if not self.current_canvas_height:
            return
        requested_height = self.inner.winfo_reqheight()
        y_offset = max(0, self.current_canvas_height - requested_height - 8)
        self.canvas.coords(self.canvas_window, 0, y_offset)
