from __future__ import annotations

import logging
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText

from glyphguard.actions.clear_chat import ClearChatAction
from glyphguard.actions.close_app import CloseAppAction
from glyphguard.actions.popup import ShowPopupAction
from glyphguard.actions.system_message import AppendSystemMessageAction
from glyphguard.actions.theme import ChangeThemeAction
from glyphguard.core.analyzer import AnalyzerReport, UnicodeAnalyzer
from glyphguard.core.command_parser import CommandParser
from glyphguard.core.dispatcher import Dispatcher
from glyphguard.core.message import Message


LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
COMMAND_REFERENCE = (
    ("\U0001f600\U0001f525\U0001f600", "show popup"),
    ("\U0001f4ac\U0001f4ac\U0001f4ac", "system message"),
    ("\U0001f7e6\u2b1b\U0001f7e6", "toggle theme"),
    ("\U0001f319\U0001f319\U0001f319", "clear chat"),
    ("\u274c\u274c\u274c", "close app"),
)


class AppWindow:
    def __init__(self) -> None:
        logging.basicConfig(
            filename=PROJECT_ROOT / "glyphguard.log",
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )

        self.root = tk.Tk()
        self.root.title("GlyphGuard")
        self.root.geometry("1040x680")
        self.root.minsize(820, 520)

        self.analyzer = UnicodeAnalyzer()
        self.parser = CommandParser.from_json(PROJECT_ROOT / "config" / "commands.json")
        self.dispatcher = Dispatcher(
            {
                "show_popup": ShowPopupAction(),
                "append_system_message": AppendSystemMessageAction(),
                "change_theme": ChangeThemeAction(),
                "clear_chat": ClearChatAction(),
                "close_app": CloseAppAction(),
            }
        )
        self.history: list[Message] = []
        self.theme_name = "light"

        self._build_widgets()
        self._apply_theme()
        self.append_system_message("GlyphGuard ready.")

    def run(self) -> None:
        self.root.mainloop()

    def _build_widgets(self) -> None:
        self.root.columnconfigure(0, weight=3)
        self.root.columnconfigure(1, weight=2)
        self.root.rowconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=0)

        self.chat_display = ScrolledText(self.root, wrap=tk.WORD, state=tk.DISABLED, height=18)
        self.chat_display.grid(row=0, column=0, sticky="nsew", padx=(12, 6), pady=(12, 6))

        right_panel = tk.Frame(self.root)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(6, 12), pady=(12, 6))
        right_panel.rowconfigure(2, weight=3)
        right_panel.rowconfigure(4, weight=2)
        right_panel.columnconfigure(0, weight=1)

        self.command_reference = tk.LabelFrame(right_panel, text="Approved Commands", padx=8, pady=6)
        self.command_reference.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self.command_reference.columnconfigure(0, weight=1)
        self.command_reference_labels: list[tk.Label] = []
        for row_index, (sequence, action_name) in enumerate(COMMAND_REFERENCE):
            label = tk.Label(
                self.command_reference,
                text=f"{sequence} -> {action_name}",
                anchor="w",
            )
            label.grid(row=row_index, column=0, sticky="ew")
            self.command_reference_labels.append(label)

        analyzer_header = tk.Frame(right_panel)
        analyzer_header.grid(row=1, column=0, sticky="ew")
        analyzer_header.columnconfigure(0, weight=1)
        tk.Label(analyzer_header, text="Analyzer").grid(row=0, column=0, sticky="w")
        self.reset_button = tk.Button(analyzer_header, text="Reset View", command=self.reset_view)
        self.reset_button.grid(row=0, column=1, sticky="e")

        self.debug_display = ScrolledText(right_panel, wrap=tk.WORD, state=tk.DISABLED, height=16)
        self.debug_display.grid(row=2, column=0, sticky="nsew", pady=(4, 10))

        tk.Label(right_panel, text="Command Log").grid(row=3, column=0, sticky="w")
        self.command_log = ScrolledText(right_panel, wrap=tk.WORD, state=tk.DISABLED, height=8)
        self.command_log.grid(row=4, column=0, sticky="nsew", pady=(4, 0))

        input_bar = tk.Frame(self.root)
        input_bar.grid(row=1, column=0, columnspan=2, sticky="ew", padx=12, pady=(6, 12))
        input_bar.columnconfigure(0, weight=1)

        self.message_input = tk.Entry(input_bar)
        self.message_input.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.message_input.bind("<Return>", self._send_from_event)

        self.send_button = tk.Button(input_bar, text="Send", command=self.send_message)
        self.send_button.grid(row=0, column=1)

    def _send_from_event(self, _event: tk.Event) -> str:
        self.send_message()
        return "break"

    def send_message(self) -> None:
        raw_text = self.message_input.get()
        if not raw_text:
            return

        self.message_input.delete(0, tk.END)
        report = self.analyzer.analyze(raw_text)
        command_name = self.parser.match(report)

        message = Message.from_raw(
            sender="You",
            raw_text=raw_text,
            normalized_text=report.normalized_text,
            detected_emojis=report.detected_emojis,
            suspicious_characters=[issue.display() for issue in report.suspicious_characters],
            triggered_command=command_name,
        )
        self.history.append(message)
        self._append_chat_line("You", raw_text)
        self._render_debug(report, command_name)

        result = self.dispatcher.dispatch(command_name, self)
        if result is not None:
            LOGGER.info("Command result: %s", result.message)
            self._append_command_log(command_name or "<none>", result.message, result.success)

    def _append_chat_line(self, sender: str, text: str) -> None:
        self.chat_display.configure(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"{sender}: {text}\n")
        self.chat_display.see(tk.END)
        self.chat_display.configure(state=tk.DISABLED)

    def _append_command_log(self, command_name: str, message: str, success: bool) -> None:
        status = "OK" if success else "IGNORED"
        self.command_log.configure(state=tk.NORMAL)
        self.command_log.insert(tk.END, f"[{status}] {command_name}: {message}\n")
        self.command_log.see(tk.END)
        self.command_log.configure(state=tk.DISABLED)

    def _render_debug(self, report: AnalyzerReport, command_name: str | None) -> None:
        suspicious = (
            "\n".join(f"- {issue.display()}" for issue in report.suspicious_characters)
            if report.suspicious_characters
            else "None"
        )
        code_points = "\n".join(f"- {point.display()}" for point in report.code_points) or "None"
        debug_text = (
            "Message\n"
            f"Raw: {report.raw_text}\n"
            f"Normalized: {report.normalized_text}\n\n"
            "Command\n"
            f"Emoji sequence: {report.emoji_sequence or 'None'}\n"
            f"Matched command: {command_name or 'None'}\n\n"
            "Suspicious Characters\n"
            f"{suspicious}\n\n"
            "Code Points\n"
            f"{code_points}\n"
        )

        self.debug_display.configure(state=tk.NORMAL)
        self.debug_display.delete("1.0", tk.END)
        self.debug_display.insert(tk.END, debug_text)
        self.debug_display.configure(state=tk.DISABLED)

    def append_system_message(self, message: str) -> None:
        self._append_chat_line("System", message)

    def reset_view(self) -> None:
        self.debug_display.configure(state=tk.NORMAL)
        self.debug_display.delete("1.0", tk.END)
        self.debug_display.configure(state=tk.DISABLED)

        self.command_log.configure(state=tk.NORMAL)
        self.command_log.delete("1.0", tk.END)
        self.command_log.configure(state=tk.DISABLED)

    def show_popup(self, title: str, message: str) -> None:
        messagebox.showinfo(title, message, parent=self.root)

    def toggle_theme(self) -> str:
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self._apply_theme()
        self.append_system_message(f"Theme changed to {self.theme_name}.")
        return self.theme_name

    def clear_chat(self) -> None:
        self.chat_display.configure(state=tk.NORMAL)
        self.chat_display.delete("1.0", tk.END)
        self.chat_display.configure(state=tk.DISABLED)

    def close_app(self) -> None:
        self.root.after(250, self.root.destroy)

    def _apply_theme(self) -> None:
        if self.theme_name == "dark":
            colors = {
                "bg": "#16191f",
                "panel": "#20242d",
                "fg": "#f3f4f6",
                "entry": "#111318",
                "button": "#2f6fed",
                "button_fg": "#ffffff",
            }
        else:
            colors = {
                "bg": "#f4f6f8",
                "panel": "#ffffff",
                "fg": "#1f2933",
                "entry": "#ffffff",
                "button": "#dce6f7",
                "button_fg": "#172033",
            }

        self.root.configure(bg=colors["bg"])

        widgets = [
            self.chat_display,
            self.debug_display,
            self.command_log,
            self.message_input,
        ]
        for widget in widgets:
            widget.configure(bg=colors["entry"], fg=colors["fg"], insertbackground=colors["fg"])

        self.send_button.configure(
            bg=colors["button"],
            fg=colors["button_fg"],
            activebackground=colors["button"],
            activeforeground=colors["button_fg"],
        )
        self.reset_button.configure(
            bg=colors["button"],
            fg=colors["button_fg"],
            activebackground=colors["button"],
            activeforeground=colors["button_fg"],
        )

        self._apply_container_theme(self.root, colors)

    def _apply_container_theme(self, widget: tk.Misc, colors: dict[str, str]) -> None:
        for child in widget.winfo_children():
            if isinstance(child, tk.LabelFrame):
                child.configure(bg=colors["bg"], fg=colors["fg"])
                self._apply_container_theme(child, colors)
            elif isinstance(child, tk.Frame):
                child.configure(bg=colors["bg"])
                self._apply_container_theme(child, colors)
            elif isinstance(child, tk.Label):
                child.configure(bg=colors["bg"], fg=colors["fg"])
