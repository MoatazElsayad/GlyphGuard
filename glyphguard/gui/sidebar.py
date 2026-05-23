from __future__ import annotations

from collections.abc import Callable
import tkinter as tk


class Sidebar(tk.Frame):
    def __init__(
        self,
        master: tk.Misc,
        conversations: list[dict[str, str]],
        on_select: Callable[[str], None],
    ) -> None:
        super().__init__(master, width=220)
        self.grid_propagate(False)
        self.conversations = conversations
        self.on_select = on_select
        self.selected_id = conversations[0]["id"]
        self.buttons: dict[str, tk.Button] = {}
        self.status_labels: dict[str, tk.Label] = {}
        self.subtitle_labels: dict[str, tk.Label] = {}
        self.rows: dict[str, tk.Frame] = {}

        self.title_label = tk.Label(self, text="GlyphGuard", anchor="w")
        self.title_label.grid(row=0, column=0, sticky="ew", padx=18, pady=(20, 0))

        self.user_label = tk.Label(self, text="Local User", anchor="w")
        self.user_label.grid(row=1, column=0, sticky="ew", padx=18, pady=(2, 22))

        self.section_label = tk.Label(self, text="Conversations", anchor="w")
        self.section_label.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 8))

        for index, conversation in enumerate(conversations, start=3):
            row = tk.Frame(self)
            row.grid(row=index, column=0, sticky="ew", padx=10, pady=4)
            row.columnconfigure(1, weight=1)

            dot = tk.Label(row, text="●", anchor="center")
            dot.grid(row=0, column=0, rowspan=2, padx=(10, 8), sticky="n")
            button = tk.Button(
                row,
                text=conversation["name"],
                anchor="w",
                relief=tk.FLAT,
                command=lambda conversation_id=conversation["id"]: self.select(conversation_id),
            )
            button.grid(row=0, column=1, sticky="ew")
            subtitle = tk.Label(row, text=conversation["subtitle"], anchor="w")
            subtitle.grid(row=1, column=1, sticky="ew", pady=(0, 7))
            status = tk.Label(row, text="local", anchor="e")
            status.grid(row=0, column=2, padx=(8, 10), sticky="ne")
            self.rows[conversation["id"]] = row
            self.buttons[conversation["id"]] = button
            self.subtitle_labels[conversation["id"]] = subtitle
            self.status_labels[conversation["id"]] = status
            for widget in (row, dot, button, subtitle, status):
                widget.bind("<Button-1>", lambda _event, conversation_id=conversation["id"]: self.select(conversation_id))

        self.grid_columnconfigure(0, weight=1)

    def select(self, conversation_id: str) -> None:
        self.selected_id = conversation_id
        self.on_select(conversation_id)

    def apply_theme(self, theme: dict[str, str], fonts: dict[str, tuple]) -> None:
        self.configure(bg=theme["sidebar_bg"])
        self.title_label.configure(bg=theme["sidebar_bg"], fg=theme["sidebar_fg"], font=fonts["app_title"])
        self.user_label.configure(bg=theme["sidebar_bg"], fg=theme["sidebar_muted"], font=fonts["muted"])
        self.section_label.configure(bg=theme["sidebar_bg"], fg=theme["sidebar_muted"], font=fonts["section"])

        for conversation_id, button in self.buttons.items():
            selected = conversation_id == self.selected_id
            row_bg = theme["selection"] if selected else theme["sidebar_bg"]
            muted = theme["sidebar_fg"] if selected else theme["sidebar_muted"]
            self.rows[conversation_id].configure(bg=row_bg, highlightthickness=1, highlightbackground=row_bg)
            button.configure(
                bg=row_bg,
                fg=theme["sidebar_fg"],
                activebackground=theme["selection"],
                activeforeground=theme["sidebar_fg"],
                borderwidth=0,
                font=fonts["conversation"],
                padx=0,
                pady=5,
            )
            self.subtitle_labels[conversation_id].configure(
                bg=row_bg,
                fg=muted,
                font=fonts["conversation_subtitle"],
            )
            self.status_labels[conversation_id].configure(
                bg=row_bg,
                fg=muted,
                font=fonts["conversation_subtitle"],
            )
            for child in self.rows[conversation_id].winfo_children():
                if isinstance(child, tk.Label) and child not in (
                    self.subtitle_labels[conversation_id],
                    self.status_labels[conversation_id],
                ):
                    child.configure(bg=row_bg, fg=theme["clean_accent"], font=fonts["conversation_subtitle"])
