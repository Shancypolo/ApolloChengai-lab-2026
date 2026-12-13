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
    start, end, due = task["start"], task["end"], task["due"]
    if end and not start:
        start = min(end, (today or date.today()).isoformat())
    return start or due, end or due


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


def sorted_tasks(tasks, day: str, manual: dict) -> list[CalendarTask]:
    """Preserve priority boundaries and apply explicit day order within each priority."""
    group = [t for t in tasks if visible_on(t, day)]
    group.sort(key=lambda t: (t["done"], PRIORITIES.index(t["priority"]), t["time"] or "24:00"))
    ranks = {key: i for i, key in enumerate(manual.get(day, []))}
    # Keep new timed tasks in their ordinary slots while reordering known peers.
    for done, priority in {(t["done"], t["priority"]) for t in group}:
        slots = [i for i,t in enumerate(group) if t["done"] == done and t["priority"] == priority and t["id"] in ranks]
        ordered = sorted((group[i] for i in slots), key=lambda t: ranks[t["id"]])
        for index, task in zip(slots, ordered):
            group[index] = task
    return group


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
    else:
        delta = date.fromisoformat(target)-date.fromisoformat(source)
        moved = {key: (date.fromisoformat(task[key])+delta).isoformat()
                 for key in ("start", "end") if task[key]}
        if not task["start"] and task["end"]:
            moved["start"] = (date.fromisoformat(interval(task)[0])+delta).isoformat()
        task.update(moved)


def move_task(calendar, task: CalendarTask, source: str, target: str, peer=None, after=False) -> None:
    """Move between dates or adopt the target row's priority and insertion point."""
    manual = calendar["order"]
    if source != target:
        reschedule(task, source, target)
        forget_order(manual, task["id"])
        return
    if peer is task:
        return
    ordered = [row for row in sorted_tasks(calendar["tasks"], target, manual) if row is not task and row["done"] == task["done"]]
    if peer in ordered:
        task["priority"] = peer["priority"]
        index = ordered.index(peer) + int(after)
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
    bars, previous, dependencies = [], {}, {}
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
        for i in TopologicalSorter(dependencies).static_order():
            bars[i][3] = max((bars[j][3]+1 for j in dependencies[i]),default=0)
    except CycleError:
        middle = len(days)//2
        n,left = week_layout(tasks,days[:middle],manual)
        m,right = week_layout(tasks,days[middle:],manual)
        return max(n,m), left+[[t,a+middle,b+middle,r] for t,a,b,r in right]
    return max((row[3]+1 for row in bars),default=0), bars
