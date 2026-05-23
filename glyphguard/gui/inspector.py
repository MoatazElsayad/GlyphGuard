from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from glyphguard.core.analyzer import AnalyzerReport, UnicodeAnalyzer
from glyphguard.core.message import Message
from glyphguard.gui.display import command_accessible_label


COMMAND_REFERENCE = (
    ("\U0001f600\U0001f525\U0001f600", "Show popup"),
    ("\U0001f4ac\U0001f4ac\U0001f4ac", "Append system message"),
    ("\U0001f7e6\u2b1b\U0001f7e6", "Toggle theme"),
    ("\U0001f319\U0001f319\U0001f319", "Clear chat"),
    ("\u274c\u274c\u274c", "Close window"),
)


class Inspector(tk.Frame):
    def __init__(self, master: tk.Misc, analyzer: UnicodeAnalyzer) -> None:
        super().__init__(master, width=320)
        self.grid_propagate(False)
        self.analyzer = analyzer
        self.theme: dict[str, str] = {}

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self.title_label = tk.Label(self, text="Unicode Inspector", anchor="w", font=("Segoe UI", 13, "bold"))
        self.title_label.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))

        self.notebook = ttk.Notebook(self, style="GlyphGuard.TNotebook")
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        self.summary_tab = tk.Frame(self.notebook)
        self.code_points_tab = tk.Frame(self.notebook)
        self.threats_tab = tk.Frame(self.notebook)
        self.commands_tab = tk.Frame(self.notebook)
        self.notebook.add(self.summary_tab, text="Summary")
        self.notebook.add(self.code_points_tab, text="Code Points")
        self.notebook.add(self.threats_tab, text="Threats")
        self.notebook.add(self.commands_tab, text="Commands")

        self._build_summary_tab()
        self._build_code_points_tab()
        self._build_threats_tab()
        self._build_commands_tab()
        self.clear()

    def _build_summary_tab(self) -> None:
        self.summary_text = tk.Text(self.summary_tab, wrap=tk.WORD, height=12, relief=tk.FLAT, padx=10, pady=10)
        self.summary_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.summary_text.configure(state=tk.DISABLED)

    def _build_code_points_tab(self) -> None:
        self.code_tree = ttk.Treeview(
            self.code_points_tab,
            columns=("character", "code_point", "name", "category"),
            show="headings",
            style="GlyphGuard.Treeview",
        )
        self.code_tree.heading("character", text="Char")
        self.code_tree.heading("code_point", text="Code")
        self.code_tree.heading("name", text="Name")
        self.code_tree.heading("category", text="Cat")
        self.code_tree.column("character", width=48, stretch=False)
        self.code_tree.column("code_point", width=78, stretch=False)
        self.code_tree.column("name", width=180, stretch=True)
        self.code_tree.column("category", width=48, stretch=False)
        self.code_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0), pady=8)

        scrollbar = tk.Scrollbar(self.code_points_tab, orient=tk.VERTICAL, command=self.code_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 8), pady=8)
        self.code_tree.configure(yscrollcommand=scrollbar.set)

    def _build_threats_tab(self) -> None:
        self.threats_text = tk.Text(self.threats_tab, wrap=tk.WORD, height=12, relief=tk.FLAT, padx=10, pady=10)
        self.threats_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.threats_text.configure(state=tk.DISABLED)

    def _build_commands_tab(self) -> None:
        self.commands_text = tk.Text(self.commands_tab, wrap=tk.WORD, height=12, relief=tk.FLAT, padx=10, pady=10)
        self.commands_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.commands_text.configure(state=tk.DISABLED)
        self.command_log: list[str] = []
        self.latest_sequence = "None"
        self.latest_command = "None"

    def show_message(self, message: Message, report: AnalyzerReport | None = None) -> None:
        report = report or self.analyzer.analyze(message.raw_text)
        self._render_summary(message, report)
        self._render_code_points(report)
        self._render_threats(report)
        self._render_commands(message, report)

    def clear(self) -> None:
        self._set_text(self.summary_text, "Select a message to inspect its Unicode details.")
        for item in self.code_tree.get_children():
            self.code_tree.delete(item)
        self.latest_sequence = "None"
        self.latest_command = "None"
        self._set_text(self.threats_text, "No message selected.")
        self._render_command_reference()

    def add_command_log(self, command_name: str, result_message: str, success: bool) -> None:
        status = "OK" if success else "IGNORED"
        self.command_log.append(f"[{status}] {command_name}: {result_message}")
        self._render_command_reference()

    def apply_theme(self, theme: dict[str, str], fonts: dict[str, tuple]) -> None:
        self.theme = theme
        self.configure(bg=theme["panel_bg"])
        self.title_label.configure(bg=theme["panel_bg"], fg=theme["text"], font=fonts["header"])

        for tab in (self.summary_tab, self.code_points_tab, self.threats_tab, self.commands_tab):
            tab.configure(bg=theme["panel_bg"])
        for text in (self.summary_text, self.threats_text, self.commands_text):
            text.configure(
                bg=theme["surface"],
                fg=theme["text"],
                insertbackground=theme["text"],
                font=fonts["body"],
                highlightthickness=1,
                highlightbackground=theme["border"],
            )

        self.code_tree.tag_configure("suspicious", background=theme["warning_bg"], foreground=theme["text"])
        self.code_tree.tag_configure("normal", background=theme["panel_bg"], foreground=theme["text"])

    def _render_summary(self, message: Message, report: AnalyzerReport) -> None:
        suspicious = len(report.suspicious_characters)
        details = (
            f"Sender              {message.sender}\n"
            f"Time                {message.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Status              {message.analysis_status.title()}\n"
            f"Risk level: {report.risk_level}\n"
            f"Suspicious characters: {suspicious}\n"
            f"Matched command: {message.triggered_command or 'None'}\n\n"
            f"Raw text\n{message.raw_text or '(empty)'}\n\n"
            f"Hidden view\n{report.hidden_visualization or '(empty)'}\n\n"
            f"NFC\n{report.normalized_nfc or '(empty)'}\n\n"
            f"NFKC\n{report.normalized_nfkc or '(empty)'}\n"
        )
        self._set_text(self.summary_text, details)

    def _render_code_points(self, report: AnalyzerReport) -> None:
        suspicious_codes = {issue.code_point for issue in report.suspicious_characters}
        for item in self.code_tree.get_children():
            self.code_tree.delete(item)
        for point in report.code_points:
            tag = "suspicious" if point.code_point in suspicious_codes else "normal"
            self.code_tree.insert(
                "",
                tk.END,
                values=(point.visible, point.code_point, point.name, point.category),
                tags=(tag,),
            )

    def _render_threats(self, report: AnalyzerReport) -> None:
        suspicious = "\n".join(f"- {issue.display()}" for issue in report.suspicious_characters) or "None"
        categories = "\n".join(f"- {category}" for category in report.threat_categories) or "None"
        scripts = ", ".join(report.scripts) or "None"
        text = (
            f"Risk Level\n{report.risk_level}\n\n"
            f"Threat Categories\n{categories}\n\n"
            f"Detected Scripts\n{scripts}\n\n"
            f"Hidden Character View\n{report.hidden_visualization or '(empty)'}\n\n"
            f"Suspicious Characters\n{suspicious}\n"
        )
        self._set_text(self.threats_text, text)

    def _render_commands(self, message: Message, report: AnalyzerReport) -> None:
        self.latest_sequence = report.emoji_sequence or "None"
        self.latest_command = message.triggered_command or "None"
        self._render_command_reference()

    def _render_command_reference(self) -> None:
        reference = "\n".join(
            f"{command_accessible_label(sequence)} -> {action}"
            for sequence, action in COMMAND_REFERENCE
        )
        log = "\n".join(self.command_log[-8:]) if self.command_log else "No commands triggered yet."
        text = (
            "Approved Commands\n"
            f"{reference}\n\n"
            "Latest Match\n"
            f"Emoji sequence: {self.latest_sequence}\n"
            f"Command: {self.latest_command}\n\n"
            "Command Log\n"
            f"{log}\n"
        )
        self._set_text(self.commands_text, text)

    @staticmethod
    def _set_text(widget: tk.Text, text: str) -> None:
        widget.configure(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.insert("1.0", text)
        widget.configure(state=tk.DISABLED)
