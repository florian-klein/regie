"""Screen dimension utilities for macOS."""

import re
import subprocess


def get_usable_screen_area() -> dict:
    """Return the usable screen area (menu bar / dock excluded).

    Values are in the top-left coordinate system used by System Events.
    """
    script = '''
use framework "AppKit"

set theScreen to current application's NSScreen's mainScreen()
set fullFrame to theScreen's frame()
set visFrame to theScreen's visibleFrame()

set screenH to item 2 of item 2 of fullFrame

set vx to item 1 of item 1 of visFrame
set vy to item 2 of item 1 of visFrame
set vw to item 1 of item 2 of visFrame
set vh to item 2 of item 2 of visFrame

-- Convert from bottom-left (NSScreen) to top-left (System Events)
set topX to vx as integer
set topY to (screenH - vy - vh) as integer
set width to vw as integer
set height to vh as integer

return ((topX as text) & "," & (topY as text) & "," & (width as text) & "," & (height as text))
'''
    result = subprocess.run(
        ["osascript", "-e", script], capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Failed to get screen info: {result.stderr}")

    parts = [int(float(x.strip())) for x in result.stdout.strip().split(",")]
    return {"x": parts[0], "y": parts[1], "width": parts[2], "height": parts[3]}


def parse_position(position_str: str, screen: dict) -> tuple[int, int, int, int]:
    """Parse a position string into (x, y, w, h).

    Formats: full | left-N/M | right-N/M | top-N/M | bottom-N/M
    """
    if position_str == "full":
        return screen["x"], screen["y"], screen["width"], screen["height"]

    m = re.match(r"(left|right|top|bottom)-(\d+)/(\d+)", position_str)
    if not m:
        raise ValueError(
            f"Invalid position '{position_str}'. "
            "Expected 'full', 'left-1/3', 'right-2/3', etc."
        )

    side = m.group(1)
    frac = int(m.group(2)) / int(m.group(3))
    sx, sy, sw, sh = screen["x"], screen["y"], screen["width"], screen["height"]

    match side:
        case "left":
            return sx, sy, int(sw * frac), sh
        case "right":
            return sx + int(sw * (1 - frac)), sy, int(sw * frac), sh
        case "top":
            return sx, sy, sw, int(sh * frac)
        case "bottom":
            return sx, sy + int(sh * (1 - frac)), sw, int(sh * frac)
