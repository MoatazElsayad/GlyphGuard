# GlyphGuard

GlyphGuard is a local Tkinter chat prototype for inspecting Unicode text before it is handled by the app. It normalizes messages, extracts visible emoji command sequences, flags suspicious or invisible characters, and routes only approved emoji sequences to safe local UI actions.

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

## Commands

These exact emoji sequences are loaded from `config/commands.json`:

| Sequence | Action |
| --- | --- |
| `😀🔥😀` | Show a popup |
| `💬💬💬` | Append a system message |
| `🟦⬛🟦` | Toggle the theme |
| `🌙🌙🌙` | Clear the chat |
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

- `glyphguard/core/` contains Unicode analysis, command parsing, and dispatch.
- `glyphguard/actions/` contains visible local UI actions only.
- `glyphguard/gui/` contains the Tkinter app window.
- `tests/` covers analyzer, parser, and dispatcher behavior.
