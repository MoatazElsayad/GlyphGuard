from __future__ import annotations

COMMAND_DESCRIPTIONS = {
    "\U0001f600\U0001f525\U0001f600": "grinning + fire + grinning",
    "\U0001f4ac\U0001f4ac\U0001f4ac": "three speech balloons",
    "\U0001f7e6\u2b1b\U0001f7e6": "blue square + black square + blue square",
    "\U0001f319\U0001f319\U0001f319": "three crescent moons",
    "\u274c\u274c\u274c": "three cross marks",
}


def command_accessible_label(sequence: str) -> str:
    description = COMMAND_DESCRIPTIONS.get(sequence)
    if description:
        return f"{sequence}  ({description})"
    return sequence
