from __future__ import annotations

import logging
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

from glyphguard.actions.clear_chat import ClearChatAction
from glyphguard.actions.close_app import CloseAppAction
from glyphguard.actions.popup import ShowPopupAction
from glyphguard.actions.system_message import AppendSystemMessageAction
from glyphguard.actions.theme import ChangeThemeAction
from glyphguard.core.analyzer import AnalyzerReport, UnicodeAnalyzer
from glyphguard.core.audit import AuditLogger
from glyphguard.core.command_parser import CommandDefinition, CommandParser
from glyphguard.core.dispatcher import Dispatcher
from glyphguard.core.message import Message
from glyphguard.core.permissions import PermissionDecision, PermissionValidator
from glyphguard.gui.composer import Composer
from glyphguard.gui.inspector import Inspector
from glyphguard.gui.sidebar import Sidebar
from glyphguard.gui.theme import get_theme, make_fonts, style_ttk
from glyphguard.gui.transcript import Transcript


LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CONVERSATIONS = [
    {"id": "general", "name": "General", "subtitle": "Local Unicode-safe chat"},
    {"id": "unicode-lab", "name": "Unicode Lab", "subtitle": "Inspect invisible and unusual text"},
    {"id": "command-tests", "name": "Command Tests", "subtitle": "Try approved local emoji commands"},
]


class AppWindow:
    def __init__(self) -> None:
        logging.basicConfig(
            filename=PROJECT_ROOT / "glyphguard.log",
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )

        self.root = tk.Tk()
        self.root.title("GlyphGuard")
        self.root.geometry("1100x720")
        self.root.minsize(900, 600)

        self.analyzer = UnicodeAnalyzer()
        self.parser = CommandParser.from_json(PROJECT_ROOT / "config" / "commands.json")
        self.permission_validator = PermissionValidator()
        self.audit_logger = AuditLogger(PROJECT_ROOT / "logs" / "audit.jsonl")
        self.dispatcher = Dispatcher(
            {
                "show_popup": ShowPopupAction(),
                "append_system_message": AppendSystemMessageAction(),
                "change_theme": ChangeThemeAction(),
                "clear_chat": ClearChatAction(),
                "close_app": CloseAppAction(),
            }
        )

        self.theme_name = "light"
        self.selected_conversation_id = "general"
        self.messages_by_conversation: dict[str, list[Message]] = {
            conversation["id"]: [] for conversation in CONVERSATIONS
        }
        self.history: list[Message] = []
        self.selected_message: Message | None = None

        self._build_widgets()
        self._apply_theme()
        self.append_system_message("GlyphGuard ready. This is a local-only chat workspace.")

    def run(self) -> None:
        self.root.mainloop()

    def _build_widgets(self) -> None:
        self.root.columnconfigure(0, minsize=220, weight=0)
        self.root.columnconfigure(1, weight=1)
        self.root.columnconfigure(2, minsize=320, weight=0)
        self.root.rowconfigure(0, weight=1)

        self.sidebar = Sidebar(self.root, CONVERSATIONS, self.select_conversation)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        self.chat_panel = tk.Frame(self.root)
        self.chat_panel.grid(row=0, column=1, sticky="nsew")
        self.chat_panel.columnconfigure(0, weight=1)
        self.chat_panel.rowconfigure(1, weight=1)

        self.header = tk.Frame(self.chat_panel)
        self.header.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 8))
        self.header.columnconfigure(0, weight=1)

        self.conversation_title = tk.Label(self.header, anchor="w", font=("Segoe UI", 15, "bold"))
        self.conversation_title.grid(row=0, column=0, sticky="ew")
        self.conversation_subtitle = tk.Label(self.header, anchor="w", font=("Segoe UI", 9))
        self.conversation_subtitle.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        self.theme_button = tk.Button(self.header, text="Dark", command=self.toggle_theme)
        self.theme_button.grid(row=0, column=1, rowspan=2, sticky="e")

        self.transcript = Transcript(self.chat_panel, self.select_message)
        self.transcript.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))

        self.composer = Composer(self.chat_panel, self.send_message)
        self.composer.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 16))
        self.message_input = self.composer.input
        self.send_button = self.composer.send_button

        self.inspector = Inspector(self.root, self.analyzer)
        self.inspector.grid(row=0, column=2, sticky="nsew")

        self._refresh_header()

    def select_conversation(self, conversation_id: str) -> None:
        self.selected_conversation_id = conversation_id
        self.sidebar.selected_id = conversation_id
        self._refresh_header()
        self._render_current_conversation()
        self.inspector.clear()

    def select_message(self, message: Message) -> None:
        self.selected_message = message
        self.inspector.show_message(message)

    def send_message(self, raw_text: str | None = None) -> None:
        if raw_text is None:
            raw_text = self.composer.get_text()
            self.composer.clear()

        if not raw_text.strip():
            return

        report = self.analyzer.analyze(raw_text)
        command_definition = self.parser.match_definition(report)
        command_name = command_definition.action if command_definition else None
        message = Message.from_raw(
            sender="You",
            raw_text=raw_text,
            conversation_id=self.selected_conversation_id,
            kind="user",
            normalized_text=report.normalized_text,
            detected_emojis=report.detected_emojis,
            suspicious_characters=[issue.display() for issue in report.suspicious_characters],
            triggered_command=command_name,
            risk_level=report.risk_level,
            threat_categories=report.threat_categories,
        )

        self._store_message(message)
        self.transcript.add_message(message)
        self.transcript.select_message(message)
        self.inspector.show_message(message, report)
        self._log_message_analysis(message, report, command_definition)

        if command_definition is not None:
            decision = self.request_permission(command_definition, report)
            self._log_permission_decision(message, command_definition, decision)
            if not decision.approved:
                denial_message = f"Command denied: {command_definition.action}"
                self._append_command_log(command_definition.action, denial_message, False)
                self.append_system_message(denial_message)
                return

        result = self.dispatcher.dispatch(command_name, self)
        if result is not None:
            LOGGER.info("Command result: %s", result.message)
            self._append_command_log(command_name or "<none>", result.message, result.success)
            self.audit_logger.log(
                "action_result",
                {
                    "message_id": message.message_id,
                    "conversation_id": message.conversation_id,
                    "action": command_name,
                    "success": result.success,
                    "result": result.message,
                },
            )
            if command_name == "show_popup":
                self.append_system_message(result.message)

    def append_system_message(self, message: str) -> None:
        system_message = Message.system(
            message,
            conversation_id=self.selected_conversation_id,
        )
        self._store_message(system_message)
        self.transcript.add_message(system_message)
        self.transcript.select_message(system_message)
        self.inspector.show_message(system_message)

    def show_popup(self, title: str, message: str) -> None:
        messagebox.showinfo(title, message, parent=self.root)

    def request_permission(
        self,
        command: CommandDefinition,
        report: AnalyzerReport,
    ) -> PermissionDecision:
        preapproved = self.permission_validator.preapproved(command)
        if preapproved is not None:
            return preapproved

        dialog = PermissionDialog(self.root, command, report)
        decision = dialog.show()
        if decision.mode == "always_allow" and decision.approved:
            return self.permission_validator.remember_allowed(command)
        return decision

    def toggle_theme(self) -> str:
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self._apply_theme()
        self._render_current_conversation()
        self.append_system_message(f"Theme changed to {self.theme_name}.")
        return self.theme_name

    def clear_chat(self) -> None:
        self.messages_by_conversation[self.selected_conversation_id] = []
        self.history = [
            message
            for message in self.history
            if message.conversation_id != self.selected_conversation_id
        ]
        self.selected_message = None
        self.transcript.clear()
        self.inspector.clear()

    def close_app(self) -> None:
        self.root.after(250, self.root.destroy)

    def reset_view(self) -> None:
        self.inspector.clear()

    def _store_message(self, message: Message) -> None:
        self.messages_by_conversation.setdefault(message.conversation_id, []).append(message)
        self.history.append(message)

    def _append_command_log(self, command_name: str, message: str, success: bool) -> None:
        self.inspector.add_command_log(command_name, message, success)

    def _log_message_analysis(
        self,
        message: Message,
        report: AnalyzerReport,
        command: CommandDefinition | None,
    ) -> None:
        self.audit_logger.log(
            "message_analyzed",
            {
                "message_id": message.message_id,
                "conversation_id": message.conversation_id,
                "source": "local",
                "emoji_sequence": report.emoji_sequence,
                "risk_level": report.risk_level,
                "threat_categories": report.threat_categories,
                "suspicious_characters": [issue.display() for issue in report.suspicious_characters],
                "matched_action": command.action if command else None,
                "permission_required": command.permission_required if command else False,
            },
        )

    def _log_permission_decision(
        self,
        message: Message,
        command: CommandDefinition,
        decision: PermissionDecision,
    ) -> None:
        self.audit_logger.log(
            "permission_decision",
            {
                "message_id": message.message_id,
                "conversation_id": message.conversation_id,
                "source": "local",
                "emoji_sequence": command.sequence,
                "action": command.action,
                "approved": decision.approved,
                "mode": decision.mode,
                "reason": decision.reason,
            },
        )

    def _render_current_conversation(self) -> None:
        messages = self.messages_by_conversation.get(self.selected_conversation_id, [])
        self.transcript.render_messages(messages)
        if self.selected_message and self.selected_message.conversation_id == self.selected_conversation_id:
            self.transcript.selected_message_id = self.selected_message.message_id

    def _refresh_header(self) -> None:
        conversation = self._current_conversation()
        self.conversation_title.configure(text=conversation["name"])
        self.conversation_subtitle.configure(text=conversation["subtitle"])

    def _current_conversation(self) -> dict[str, str]:
        for conversation in CONVERSATIONS:
            if conversation["id"] == self.selected_conversation_id:
                return conversation
        return CONVERSATIONS[0]

    def _apply_theme(self) -> None:
        theme = get_theme(self.theme_name)
        fonts = make_fonts(self.root)
        theme = {**theme, "fonts": fonts}
        style_ttk(self.root, theme)

        self.root.configure(bg=theme["app_bg"])
        self.chat_panel.configure(bg=theme["panel_bg"])
        self.header.configure(bg=theme["panel_bg"])
        self.conversation_title.configure(bg=theme["panel_bg"], fg=theme["text"], font=fonts["header"])
        self.conversation_subtitle.configure(bg=theme["panel_bg"], fg=theme["muted_text"], font=fonts["muted"])
        self.theme_button.configure(
            text="Light" if self.theme_name == "dark" else "Dark",
            bg=theme["button_bg"],
            fg=theme["button_fg"],
            activebackground=theme["button_bg"],
            activeforeground=theme["button_fg"],
            font=fonts["button"],
            relief=tk.FLAT,
            padx=14,
            pady=6,
        )

        self.sidebar.apply_theme(theme, fonts)
        self.transcript.apply_theme(theme)
        self.composer.apply_theme(theme, fonts)
        self.inspector.apply_theme(theme, fonts)


class PermissionDialog:
    def __init__(
        self,
        parent: tk.Tk,
        command: CommandDefinition,
        report: AnalyzerReport,
    ) -> None:
        self.parent = parent
        self.command = command
        self.report = report
        self.decision = PermissionDecision(False, "deny", "Permission dialog closed.")

    def show(self) -> PermissionDecision:
        window = tk.Toplevel(self.parent)
        window.title("Approve Local Command")
        window.transient(self.parent)
        window.grab_set()
        window.resizable(False, False)

        frame = tk.Frame(window, padx=18, pady=16)
        frame.grid(row=0, column=0, sticky="nsew")
        tk.Label(frame, text="Incoming local action request", font=("Segoe UI", 12, "bold")).grid(
            row=0,
            column=0,
            columnspan=3,
            sticky="w",
            pady=(0, 10),
        )
        details = (
            f"Action: {self.command.action}\n"
            f"Sequence: {self.command.sequence}\n"
            f"Risk: {self.report.risk_level}\n"
            f"Threats: {', '.join(self.report.threat_categories) or 'none'}\n\n"
            f"{self.command.description}"
        )
        tk.Label(frame, text=details, justify=tk.LEFT, anchor="w").grid(
            row=1,
            column=0,
            columnspan=3,
            sticky="ew",
            pady=(0, 14),
        )

        def choose(decision: PermissionDecision) -> None:
            self.decision = decision
            window.destroy()

        tk.Button(
            frame,
            text="Allow Once",
            command=lambda: choose(PermissionDecision(True, "allow_once", "Approved by local user.")),
        ).grid(row=2, column=0, padx=(0, 8), sticky="ew")
        tk.Button(
            frame,
            text="Deny",
            command=lambda: choose(PermissionDecision(False, "deny", "Denied by local user.")),
        ).grid(row=2, column=1, padx=8, sticky="ew")
        tk.Button(
            frame,
            text="Always Allow",
            command=lambda: choose(PermissionDecision(True, "always_allow", "Trusted by local user.")),
        ).grid(row=2, column=2, padx=(8, 0), sticky="ew")

        for column in range(3):
            frame.columnconfigure(column, weight=1)

        window.protocol("WM_DELETE_WINDOW", lambda: choose(PermissionDecision(False, "deny", "Permission dialog closed.")))
        window.update_idletasks()
        x = self.parent.winfo_rootx() + (self.parent.winfo_width() // 2) - (window.winfo_width() // 2)
        y = self.parent.winfo_rooty() + (self.parent.winfo_height() // 2) - (window.winfo_height() // 2)
        window.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.parent.wait_window(window)
        return self.decision
