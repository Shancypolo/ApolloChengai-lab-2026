"""Pure window placement and resizing rules in macOS screen coordinates."""
from typing import Sequence
from .note_and_task_model import Sheet, SheetKind

Point = tuple[float, float]
"""Horizontal and vertical coordinates in screen points, measured from bottom left."""

Frame = tuple[float, float, float, float]
"""Left, bottom, width and height of a sheet or a display’s usable area."""


def available_origin(kind: SheetKind, notes: Sequence[Sheet], screen: Frame) -> Point:
    """Scan right to left for free space, then cascade if all grid slots are taken."""
    left, bottom, width, height = screen
    needed = 260

    def separated(point: Point, note: Sheet) -> bool:
        """Test whether the proposed rectangle and one existing note are disjoint."""
        x, y = point
        other_height = note.get("height", 260)
        return (x+260 <= note["x"] or x >= note["x"]+note.get("width", 260)
                or y+needed <= note["y"] or y >= note["y"]+other_height)

    first = left+width-284, bottom+height-needed-24
    positions = ((first[0]-276*col, first[1]-396*row)
                 for col in range(max(1, int(width//276)))
                 for row in range(max(1, int(height//396))))
    offset = 24*(1+len(notes)%8)
    return next((p for p in positions if all(separated(p, n) for n in notes)),
                (first[0]-offset, first[1]-offset))


def fit(x: float, y: float, width: float, height: float, screens: Sequence[Frame]) -> Point:
    """Find the nearest visible origin across displays for a panel of the specified size."""
    def inside(rect: Frame) -> Point:
        """Clamp the proposed bottom-left origin to one usable display rectangle."""
        left, bottom, w, h = rect
        return (max(left, min(x, left+w-width)), max(bottom, min(y, bottom+h-height)))
    return min(map(inside, screens), key=lambda p: (p[0]-x)**2 + (p[1]-y)**2)


def resized(frame: Frame, edges: str, dx: float, dy: float, screen: Frame, minimum: Point = (234,140)) -> Frame:
    """Apply a drag delta to the selected edges while respecting the minimum and display bounds."""
    x, y, width, height = frame
    left, bottom, sw, sh = screen
    right, top = x+width, y+height
    if "l" in edges:
        x = max(left, min(x+dx, right-minimum[0]))
    if "r" in edges:
        right = min(left+sw, max(right+dx, x+minimum[0]))
    if "b" in edges:
        y = max(bottom, min(y+dy, top-minimum[1]))
    if "t" in edges:
        top = min(bottom+sh, max(top+dy, y+minimum[1]))
    return x, y, right-x, top-y


def grow_frame(frame: Frame, required: float, screen: Frame) -> Frame:
    """Increase height downward first and shift upward only when the bottom edge is reached."""
    x, y, width, height = frame
    wanted = min(screen[3], max(height, required))
    return x, max(screen[1], y+height-wanted), width, wanted
