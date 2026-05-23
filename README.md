# GlyphGuard

GlyphGuard is a local Tkinter chat and Unicode security lab for inspecting text before it is handled by the app. It normalizes messages, extracts visible emoji command sequences, flags suspicious or invisible characters, classifies local risk, and routes only approved emoji sequences to safe local UI actions.

The project is intentionally local-only: no network access, hidden automation, clipboard access, screenshots, or file operations are triggered by chat messages.

## Run

From this directory:

```powershell
python main.py
```

You can also run the package entrypoint:

```powershell
python -m glyphguard
```

## GUI Overview

- Sidebar: local mock conversations for `General`, `Unicode Lab`, and `Command Tests`.
- Chat panel: real chat-style message bubbles with sender, timestamp, and analysis status.
- Composer: multi-line message input where `Enter` sends and `Shift+Enter` inserts a newline.
- Inspector: per-message Unicode summary, code point table, approved command reference, and command log.
- Threats: risk level, mixed-script detection, hidden-character visualization, suspicious character details, and spoof-risk categories.
- Theme toggle: switches between light and dark local UI themes.

## Commands

These exact emoji sequences are loaded from structured entries in `config/commands.json`. Every command is a visible local action and can require explicit local approval.

| Sequence | Action |
| --- | --- |
| `😀🔥😀` | Show a popup |
| `💬💬💬` | Append a system message |
| `🟦⬛🟦` | Toggle the theme |
| `🌙🌙🌙` | Clear the current chat |
| `❌❌❌` | Close the window |

## Tests

Run the standard-library test suite:

```powershell
python -m unittest discover -v
```

Optionally compile-check the package:

```powershell
python -m compileall .
```

## Project Shape

- `glyphguard/core/` contains Unicode analysis, command parsing, dispatch, and message records.
- `glyphguard/core/audit.py` writes JSONL security-style audit events to ignored local logs.
- `glyphguard/core/permissions.py` contains the local permission decision model.
- `glyphguard/actions/` contains visible local UI actions only.
- `glyphguard/gui/` contains the Tkinter app window and chat UI components.
- `tests/` covers analyzer, parser, dispatcher, message model, and GUI smoke behavior.

## Current Safety Model

- Local commands require approval unless trusted for the current session.
- Audit events include message analysis, matched action, risk level, permission decisions, and action results.
- Hidden characters are displayed with markers such as `[ZWSP]` and `[RLO]`.
- Networking, remote execution, persistence, screenshots, clipboard access, and arbitrary command execution are intentionally not implemented.
