"""The notebook is a Python dictionary. Each sticky and each task is a smaller
dictionary inside it. TypedDict gives editors field names and type hints, while
validate() checks the actual values read from disk.
"""
from typing import Literal, TypedDict
from datetime import date
from .calendar_schedule import CalendarTask, make_task, validate_task

SheetKind = Literal["sticky"]


class CalendarState(TypedDict):
    """Persistent calendar window, display choices, task records and day-specific ordering."""
    paper: str
    locked: bool
    font: int
    tasks: list[CalendarTask]
    order: dict[str, list[str]]
    """A date maps to task IDs in the order chosen by dragging on that day."""
    visible: bool
    completed: bool
    """Always true so earlier 2.0 builds can still read the notebook."""
    view: str
    x: float
    y: float
    width: float
    height: float


def empty_calendar() -> CalendarState:
    """Return independent collections for a new local calendar."""
    return CalendarState(paper="Sage", locked=False, font=16, tasks=[], order={}, visible=False, completed=True,
                         view="month", x=60, y=120, width=1050, height=680)


def upgrade(data: dict) -> None:
    """Import legacy rows once on the upgrade date without touching sticky text."""
    if data.get("version") == 2:
        # Older builds let users hide finished tasks. All tasks are visible now.
        data["calendar"]["completed"] = True
        return
    if data.get("version") != 1:
        return
    calendar = empty_calendar()
    calendar["font"] = data["font"]
    notes = []
    for note in data["notes"]:
        if note["kind"] == "list":
            for row in note["items"]:
                if row["text"].strip():
                    calendar["tasks"].append(make_task(row["text"], due=date.today().isoformat(), done=row["done"]))
        else:
            notes.append(note)
    calendar["visible"] = bool(calendar["tasks"])
    data.update(version=2, notes=notes, calendar=calendar)


class TrayState(TypedDict):
    """Saved tray origin in screen points and whether the tools are hidden."""

    x: float
    y: float
    collapsed: bool


class SheetOptions(TypedDict, total=False):
    """Optional window and font overrides for a sticky."""

    width: float
    height: float
    font: int


class Sheet(SheetOptions):
    """One numbered desktop window. Its number is unique among open sheets."""

    text: str
    kind: SheetKind
    number: int
    x: float
    y: float
    locked: bool
    paper: str


class OptionalPreferences(TypedDict, total=False):
    """Older notebooks can omit these preferences and use the defaults."""

    easy_resize: bool
    """Older notebooks use the wider resize targets by default."""
    tutorial_versions: list[str]
    """Versions already introduced, independent of whether their notes still exist."""


class Notebook(OptionalPreferences):
    """The complete JSON document, including preferences shared by all sheets."""

    version: int
    language: Literal["en", "zh"]
    font: int
    tray: TrayState
    notes: list[Sheet]
    calendar: CalendarState


PAPERS: dict[str, str] = {
    "Oat": "E3DDD3", "Sage": "A3B18A", "Mist Blue": "B0B7C6",
    "Dusty Mauve": "C8B6C6", "Taupe": "C4AFA1", "Clay": "DAD7CD",
}
"""Paper names map to six-digit sRGB colors shared by both sheet types."""


def initial() -> Notebook:
    """Return independent empty collections and defaults for a new notebook."""
    return {"version": 2, "calendar": empty_calendar(), "language": "en", "font": 16,
            "tray": {"x": 0, "y": 0, "collapsed": False}, "notes": []}


def create(state: Notebook, kind: SheetKind, x: float, y: float) -> Sheet:
    """Append a sheet with the lowest unused positive number and return its editable record."""
    if kind != "sticky":
        raise ValueError("Unknown sheet type")
    # If the open stickies are 1 and 3, reuse 2 before assigning 4.
    used_numbers = {note["number"] for note in state["notes"]}
    number = 1
    while number in used_numbers:
        number += 1

    note = Sheet(number=number, kind=kind, x=x, y=y, locked=False, paper="Oat", text="")
    state["notes"].append(note)
    return note


def validate(data: Notebook) -> None:
    """Reject malformed preferences, duplicate numbers and incompatible sheet contents."""
    def position(obj):
        """Check that both screen coordinates are finite and within plausible bounds."""
        return all(isinstance(obj[k], (float, int)) and abs(obj[k]) < 1e7 for k in ("x", "y"))
    if (data["version"] != 2 or data["language"] not in ("en", "zh")
            or not isinstance(data.get("easy_resize", True), bool)
            or data["font"] not in range(12, 25) or not position(data["tray"])
            or not isinstance(data["tray"]["collapsed"], bool)
            or not isinstance(data["notes"], list)):
        raise ValueError("Invalid J Notes settings")
    history = data.get("tutorial_versions", [])
    if not isinstance(history, list) or not all(isinstance(v, str) for v in history):
        raise ValueError("Invalid tutorial history")
    used = set()
    for n in data["notes"]:
        num = n["number"]
        if (type(num) is not int or num < 1 or num in used or not position(n)
                or n["paper"] not in PAPERS or not isinstance(n["locked"], bool)):
            raise ValueError("Invalid note")
        if (n.get("font", data["font"]) not in range(12, 25)
                or not 234 <= n.get("width", 260) <= 100000
                or not 140 <= n.get("height", 260) <= 100000):
            raise ValueError("Invalid sheet size")
        used.add(num)
        if n["kind"] != "sticky" or not isinstance(n["text"], str):
            raise ValueError("Invalid sticky note")
    cal = data["calendar"]
    if (cal["paper"] not in PAPERS or cal["font"] not in range(12,25)
            or not isinstance(cal["locked"], bool) or not position(cal) or not isinstance(cal["tasks"], list)
            or not isinstance(cal["order"], dict) or cal["view"] not in ("month","week")
            or not all(isinstance(cal[k],bool) for k in ("visible","completed"))
            or not all(0 < cal[k] < 100000 for k in ("width","height"))):
        raise ValueError("Invalid calendar settings")
    ids = set()
    for task in cal["tasks"]:
        validate_task(task)
        if task["id"] in ids:
            raise ValueError("Duplicate task identifier")
        ids.add(task["id"])
    for order in cal["order"].values():
        if not isinstance(order, list) or not all(isinstance(i,str) for i in order):
            raise ValueError("Invalid manual ordering")
