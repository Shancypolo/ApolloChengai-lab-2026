"""Calendar task dates and ordering, independent of the AppKit views."""
from calendar import Calendar, monthrange
from graphlib import TopologicalSorter, CycleError
from datetime import date, datetime, timedelta
from typing import TypedDict
from uuid import uuid4

PRIORITIES = ("high", "mid", "low")
"""Display order is always high first, even for manually positioned tasks."""


class CalendarTask(TypedDict):
    """An editable task. Empty strings mean no date or time, never midnight."""
    id: str
    content: str
    due: str
    time: str
    priority: str
    start: str
    end: str
    done: bool


def make_task(content: str, due="", time="", priority="low", start="", end="", done=False) -> CalendarTask:
    """Create an independent record with an identity that survives edits and moves."""
    task = CalendarTask(id=uuid4().hex, content=content.strip(), due=due, time=time,
                        priority=priority, start=start, end=end, done=done)
    validate_task(task)
    return task


def validate_task(task: CalendarTask) -> None:
    """Require meaningful text and validate optional date and time boundaries."""
    if not task["content"].strip():
        raise ValueError("Enter task content.")
    if task["priority"] not in PRIORITIES or not isinstance(task["done"], bool) or not task["id"]:
        raise ValueError("Invalid task details.")
    for key in ("due", "start", "end"):
        value = task[key]
        if not isinstance(value, str) or (value and date.fromisoformat(value).isoformat() != value):
            raise ValueError("Use YYYY-MM-DD.")
    if not any(task[k] for k in ("due", "start", "end")):
        raise ValueError("Choose at least one date.")
    if task["start"] and not task["end"]:
        raise ValueError("Choose an end date for this start.")
    if task["start"] and task["end"] and task["end"] < task["start"]:
        raise ValueError("End must be on or after start.")
    clock = task["time"]
    if not isinstance(clock, str) or (clock and datetime.strptime(clock, "%H:%M").strftime("%H:%M") != clock):
        raise ValueError("Use HH:MM.")


def interval(task: CalendarTask, today=None) -> tuple[str, str]:
    """Resolve a planning range at display time so an implicit start tracks today."""
    if not task["end"]:
        # A deadline without a range appears on just one day.
        return task["due"], task["due"]

    if task["start"]:
        return task["start"], task["end"]

    # An end-only task starts today. After it expires, keep it on its last day.
    current_day = (today or date.today()).isoformat()
    first_day = min(current_day, task["end"])
    return first_day, task["end"]


def visible_on(task: CalendarTask, day: str) -> bool:
    """Include the due marker even when it lies outside the planning interval."""
    first, last = interval(task)
    return bool(day) and (first <= day <= last or day == task["due"])


def shift_period(anchor: date, months: int) -> date:
    """Change month without overflowing February or the end of a year."""
    year, index = divmod(anchor.year*12+anchor.month-1+months, 12)
    return date(year, index+1, min(anchor.day, monthrange(year, index+1)[1]))


def week_rows(anchor: date, view: str, first_weekday: int = 0) -> list[list[date]]:
    """Return whole weeks including the adjacent days shown in a month grid."""
    if view == "month":
        return Calendar(first_weekday).monthdatescalendar(anchor.year, anchor.month)
    start = anchor - timedelta(days=(anchor.weekday()-first_weekday) % 7)
    return [[start+timedelta(days=n) for n in range(7)]]


def task_sort_key(task: CalendarTask) -> tuple[bool, int, str]:
    """Sort unfinished tasks first, then by priority, then by time."""
    priority_number = PRIORITIES.index(task["priority"])
    # Every real time comes before this placeholder. It is never saved.
    sorting_time = task["time"] or "24:00"
    return task["done"], priority_number, sorting_time


def sorted_tasks(tasks, day: str, manual: dict) -> list[CalendarTask]:
    """Return a new list for one day without rearranging the saved task list."""
    rows = [task for task in tasks if visible_on(task, day)]
    rows.sort(key=task_sort_key)
    if day not in manual:
        return rows

    # Each group can be rearranged independently. A low priority task can
    # never jump ahead of a high priority task just because it was dragged.
    saved_order = manual[day]
    position = {task_id: index for index, task_id in enumerate(saved_order)}
    groups = {}
    for index, task in enumerate(rows):
        if task["id"] in position:
            group = (task["done"], task["priority"])
            groups.setdefault(group, []).append(index)

    # Only refill previously dragged positions. New tasks keep their time slots.
    for indexes in groups.values():
        dragged = [rows[index] for index in indexes]
        dragged.sort(key=lambda task: position[task["id"]])
        for index, task in zip(indexes, dragged):
            rows[index] = task
    return rows


def forget_order(manual: dict, task_id: str) -> None:
    """Discard stale per-day positions when a task is deleted or rescheduled."""
    for key in list(manual):
        manual[key] = [i for i in manual[key] if i != task_id]
        if len(manual[key]) < 2:
            del manual[key]


def reschedule(task: CalendarTask, source: str, target: str) -> None:
    """Move a range by the grabbed day's offset, retaining its inclusive duration."""
    if not target:
        raise ValueError("Choose at least one date.")
    if task["due"]:
        task["due"] = target
        return

    # Moving a three-day task by two days moves both ends by two days.
    first_day, last_day = interval(task)
    distance = date.fromisoformat(target) - date.fromisoformat(source)
    new_start = date.fromisoformat(first_day) + distance
    new_end = date.fromisoformat(last_day) + distance
    task["start"] = new_start.isoformat()
    task["end"] = new_end.isoformat()


def move_task(calendar, task: CalendarTask, source: str, target: str, peer=None, after=False) -> None:
    """Move between dates or adopt the target row's priority and insertion point."""
    manual = calendar["order"]
    if source != target:
        reschedule(task, source, target)
        forget_order(manual, task["id"])
        return
    if peer is task:
        return
    # Remove the moving row before finding its new position.
    ordered = []
    for row in sorted_tasks(calendar["tasks"], target, manual):
        if row is not task and row["done"] == task["done"]:
            ordered.append(row)

    if peer in ordered:
        task["priority"] = peer["priority"]
        index = ordered.index(peer)
        if after:
            index += 1
    else:
        index = len(ordered)
        if ordered:
            task["priority"] = ordered[-1]["priority"]
    ordered.insert(index, task)
    ids = [row["id"] for row in ordered]
    manual[target] = [key for key in manual.get(target, []) if key not in ids] + ids


def week_layout(tasks, days, manual):
    """Use a precedence graph to align range strips across the entire week.

    A section is split only when manual row orders make a continuous bar impossible.
    Each result is a task, its first and last column and its zero-based lane.
    """
    day_keys = [d.isoformat() for d in days]
    columns = [sorted_tasks(tasks, day, manual) for day in day_keys]
    # Each bar contains [task, first column, last column, row number].
    bars = []
    previous = {}  # Task ID to bar index in the previous day.
    dependencies = {}  # Bar index to the bars that must appear above it.
    for col, entries in enumerate(columns):
        current = {}
        prior = None
        for task in entries:
            key = task["id"]
            start,end = interval(task)
            if key in previous and start < day_keys[col] <= end:
                index = previous[key]
                bars[index][2] = col
            else:
                index = len(bars)
                bars.append([task,col,col,0])
                dependencies[index] = set()
            current[key] = index
            if prior is not None:
                dependencies[index].add(prior)
            prior = index
        previous = current
    try:
        # Place each bar after the bars above it have received row numbers.
        for index in TopologicalSorter(dependencies).static_order():
            row = 0
            for above in dependencies[index]:
                row = max(row, bars[above][3] + 1)
            bars[index][3] = row
    except CycleError:
        # For example, Monday puts A above B and Tuesday puts B above A.
        # Split the week so each half can honor its own order.
        middle = len(days) // 2
        left_count, left = week_layout(tasks, days[:middle], manual)
        right_count, right = week_layout(tasks, days[middle:], manual)
        for task, first, last, row in right:
            left.append([task, first + middle, last + middle, row])
        return max(left_count, right_count), left

    row_count = max((bar[3] + 1 for bar in bars), default=0)
    return row_count, bars
