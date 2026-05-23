from __future__ import annotations

import tkinter as tk
from tkinter import font
from tkinter import ttk


LIGHT_THEME = {
    "app_bg": "#eef3f8",
    "sidebar_bg": "#172033",
    "sidebar_fg": "#f8fafc",
    "sidebar_muted": "#a9b4c7",
    "sidebar_hover": "#22304a",
    "panel_bg": "#f8fafc",
    "panel_alt": "#eef3f8",
    "surface": "#ffffff",
    "text": "#18202f",
    "muted_text": "#64748b",
    "border": "#d8e0ea",
    "input_bg": "#ffffff",
    "user_bubble": "#dbeafe",
    "user_bubble_alt": "#cfe4ff",
    "system_bubble": "#eef2f7",
    "warning_bg": "#fff3cd",
    "warning_accent": "#b7791f",
    "command_bg": "#e0f2fe",
    "command_accent": "#0369a1",
    "clean_accent": "#15803d",
    "button_bg": "#2563eb",
    "button_fg": "#ffffff",
    "button_disabled": "#bfdbfe",
    "selection": "#2f6fed",
    "selection_soft": "#e7efff",
    "shadow": "#c8d3df",
}

DARK_THEME = {
    "app_bg": "#101419",
    "sidebar_bg": "#0b1220",
    "sidebar_fg": "#f8fafc",
    "sidebar_muted": "#8ea0bb",
    "sidebar_hover": "#182338",
    "panel_bg": "#171d27",
    "panel_alt": "#202938",
    "surface": "#111827",
    "text": "#f8fafc",
    "muted_text": "#a8b3c7",
    "border": "#2b3546",
    "input_bg": "#0f1724",
    "user_bubble": "#1e3a5f",
    "user_bubble_alt": "#224772",
    "system_bubble": "#263241",
    "warning_bg": "#3a2d12",
    "warning_accent": "#f0b84d",
    "command_bg": "#123047",
    "command_accent": "#38bdf8",
    "clean_accent": "#4ade80",
    "button_bg": "#3b82f6",
    "button_fg": "#ffffff",
    "button_disabled": "#1d4f8f",
    "selection": "#3b82f6",
    "selection_soft": "#1a3155",
    "shadow": "#0b1220",
}

FONT_FAMILIES = (
    "Segoe UI",
    "Arial",
    "Helvetica",
    "TkDefaultFont",
)

EMOJI_FONT_FAMILIES = (
    "Segoe UI Emoji",
    "Noto Color Emoji",
    "Noto Emoji",
    "Apple Color Emoji",
    "Twitter Color Emoji",
    "EmojiOne Color",
    "Symbola",
    "DejaVu Sans",
)

MONO_FONT_FAMILIES = (
    "Cascadia Mono",
    "Consolas",
    "Courier New",
    "TkFixedFont",
)


def choose_font_family(root: tk.Misc, candidates: tuple[str, ...]) -> str:
    available = {family.lower(): family for family in font.families(root)}
    for candidate in candidates:
        if candidate.lower() in available:
            return available[candidate.lower()]
    return candidates[-1]


def make_fonts(root: tk.Misc) -> dict[str, tuple[str, int] | tuple[str, int, str]]:
    body = choose_font_family(root, FONT_FAMILIES)
    emoji = choose_font_family(root, EMOJI_FONT_FAMILIES)
    mono = choose_font_family(root, MONO_FONT_FAMILIES)

    return {
        "app_title": (body, 20, "bold"),
        "section": (body, 9, "bold"),
        "conversation": (body, 10, "bold"),
        "conversation_subtitle": (body, 8),
        "header": (body, 16, "bold"),
        "body": (body, 10),
        "body_bold": (body, 10, "bold"),
        "muted": (body, 9),
        "meta": (body, 8, "bold"),
        "status": (body, 8, "bold"),
        "button": (body, 9, "bold"),
        "emoji": (emoji, 12),
        "emoji_large": (emoji, 14),
        "mono": (mono, 9),
    }


def get_theme(theme_name: str) -> dict[str, str]:
    return DARK_THEME if theme_name == "dark" else LIGHT_THEME


def style_ttk(root: tk.Tk, theme: dict[str, str]) -> None:
    style = ttk.Style(root)
    fonts = theme.get("fonts", {})
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "GlyphGuard.TNotebook",
        background=theme["panel_bg"],
        bordercolor=theme["border"],
        tabmargins=(0, 4, 0, 0),
    )
    style.configure(
        "GlyphGuard.TNotebook.Tab",
        background=theme["panel_alt"],
        foreground=theme["text"],
        padding=(12, 7),
        font=fonts.get("button"),
    )
    style.map(
        "GlyphGuard.TNotebook.Tab",
        background=[("selected", theme["panel_bg"])],
        foreground=[("selected", theme["text"])],
    )
    style.configure(
        "GlyphGuard.Treeview",
        background=theme["panel_bg"],
        fieldbackground=theme["panel_bg"],
        foreground=theme["text"],
        bordercolor=theme["border"],
        rowheight=26,
        font=fonts.get("mono"),
    )
    style.configure(
        "GlyphGuard.Treeview.Heading",
        background=theme["panel_alt"],
        foreground=theme["text"],
        relief="flat",
        font=fonts.get("section"),
    )
