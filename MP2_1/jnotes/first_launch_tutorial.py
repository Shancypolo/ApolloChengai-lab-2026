"""Editable welcome text shown on the first launch of each release."""

from . import __version__
from .note_and_task_model import Notebook

TUTORIAL_TEXT = """🌐 Settings → Language
切换语言：设置 → 语言

📝 Drag a note from the tray.
📅 Click the calendar icon.
＋ Click a day to add a task.
↔️ Drag tasks across days.
↕️ Drop on a task to rank it.
💾 Changes save as you go."""
"""The first sticky is ordinary user-editable text once saved."""


def needs_tutorial(state: Notebook, version: str = __version__) -> bool:
    """Check release history without changing older notebooks that lack the field."""
    return version not in state.get("tutorial_versions", [])
