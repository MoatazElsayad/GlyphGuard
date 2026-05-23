from __future__ import annotations

from collections.abc import Callable
import tkinter as tk


class Composer(tk.Frame):
    def __init__(self, master: tk.Misc, on_send: Callable[[str], None]) -> None:
        super().__init__(master)
        self.on_send = on_send
        self.placeholder = "Type a message..."
        self.placeholder_visible = False
        self.theme: dict[str, str] = {}
        self.fonts: dict[str, tuple] = {}
        self.columnconfigure(0, weight=1)

        self.input_shell = tk.Frame(self, padx=10, pady=8)
        self.input_shell.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.input_shell.columnconfigure(0, weight=1)

        self.input = tk.Text(self.input_shell, height=3, wrap=tk.WORD, undo=True, relief=tk.FLAT, borderwidth=0)
        self.input.grid(row=0, column=0, sticky="ew")
        self.input.bind("<KeyRelease>", self._on_text_changed)
        self.input.bind("<Return>", self._send_from_return)
        self.input.bind("<Shift-Return>", self._allow_newline)
        self.input.bind("<FocusIn>", self._hide_placeholder)
        self.input.bind("<FocusOut>", self._show_placeholder_if_empty)

        self.send_button = tk.Button(self, text="Send", command=self.send, state=tk.DISABLED)
        self.send_button.grid(row=0, column=1, sticky="nsew")
        self.helper_label = tk.Label(self, text="Enter to send · Shift+Enter for newline", anchor="w")
        self.helper_label.grid(row=1, column=0, sticky="ew", pady=(5, 0))
        self._show_placeholder_if_empty()

    def get_text(self) -> str:
        if self.placeholder_visible:
            return ""
        return self.input.get("1.0", "end-1c")

    def set_text(self, text: str) -> None:
        self._hide_placeholder()
        self.input.delete("1.0", tk.END)
        self.input.insert("1.0", text)
        self._update_button_state()

    def clear(self) -> None:
        self.input.delete("1.0", tk.END)
        self._update_button_state()
        self._show_placeholder_if_empty()

    def send(self) -> None:
        text = self.get_text()
        if not text.strip():
            self._update_button_state()
            return
        self.clear()
        self.on_send(text)

    def _send_from_return(self, _event: tk.Event) -> str:
        if self.placeholder_visible:
            return "break"
        self.send()
        return "break"

    def _allow_newline(self, _event: tk.Event) -> str:
        if self.placeholder_visible:
            self._hide_placeholder()
        self.input.insert(tk.INSERT, "\n")
        return "break"

    def _on_text_changed(self, _event: tk.Event) -> None:
        self._update_button_state()

    def _update_button_state(self) -> None:
        self.send_button.configure(state=tk.NORMAL if self.get_text().strip() else tk.DISABLED)

    def _hide_placeholder(self, _event: tk.Event | None = None) -> None:
        if not self.placeholder_visible:
            return
        self.placeholder_visible = False
        self.input.delete("1.0", tk.END)
        if self.theme and self.fonts:
            self.input.configure(fg=self.theme["text"], font=self.fonts["body"])

    def _show_placeholder_if_empty(self, _event: tk.Event | None = None) -> None:
        if self.input.get("1.0", "end-1c"):
            return
        self.placeholder_visible = True
        self.input.insert("1.0", self.placeholder)
        if self.theme and self.fonts:
            self.input.configure(fg=self.theme["muted_text"], font=self.fonts["body"])

    def apply_theme(self, theme: dict[str, str], fonts: dict[str, tuple]) -> None:
        self.theme = theme
        self.fonts = fonts
        self.configure(bg=theme["panel_bg"])
        self.input_shell.configure(
            bg=theme["input_bg"],
            highlightthickness=1,
            highlightbackground=theme["border"],
            highlightcolor=theme["selection"],
        )
        self.input.configure(
            bg=theme["input_bg"],
            fg=theme["muted_text"] if self.placeholder_visible else theme["text"],
            insertbackground=theme["text"],
            font=fonts["body"],
        )
        self.send_button.configure(
            bg=theme["button_bg"],
            fg=theme["button_fg"],
            activebackground=theme["button_bg"],
            activeforeground=theme["button_fg"],
            disabledforeground=theme["button_fg"],
            font=fonts["button"],
            relief=tk.FLAT,
            padx=16,
        )
        self.helper_label.configure(bg=theme["panel_bg"], fg=theme["muted_text"], font=fonts["conversation_subtitle"])
