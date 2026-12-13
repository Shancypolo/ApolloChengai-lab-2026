# Building J Notes

## VS Code and AppKit

Open **MP2_1** directly with **File → Open Folder** so VS Code reads this folder’s settings. The project uses a local Python 3.9 environment. On a fresh checkout, create it from inside MP2_1.

```sh
/usr/bin/python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

If VS Code previously selected system Python, run **Python: Select Interpreter** from the Command Palette and choose `.venv/bin/python`. The `pyobjc-framework-Cocoa` package provides `AppKit`. Verify it with `.venv/bin/python -c "import AppKit; print(AppKit.__file__)"`.

## Build and verification

From **MP2_1** on an Apple silicon Mac with Python 3.9 and Apple Command Line Tools, run the following in Terminal.

```sh
./build_macos_disk_image.sh
```

The script installs dependencies under `.build`, copies the saved icons, bundles Python and PyObjC, checks the local signature and verifies `J Notes.dmg`. It mounts a temporary HFS+ volume under `.build` so cloud file metadata stays out of the signature. The installer remembers the absolute path to this checkout’s UserData directory.

When the local `tests` folder is present, the script runs unit tests, isolated AppKit checks and version upgrade tests before packaging. The tests require a signed-in graphical Mac session. Tests and design comparisons are local development materials excluded from Git. Building from a checkout without the tests folder skips these checks.

## Icons

The build uses `JNotes.icns` directly. The color circles, dropdowns and folded corner are saved as Retina PNGs beside the Python files in `jnotes`. Replace the corresponding image and rebuild to change its appearance. Preserve the filenames and dimensions. The other buttons use built-in macOS symbols.

## Source guide

Open **MP2_1** in VS Code. Python docstrings describe classes and functions, and typed records document the JSON fields. Use a Python language service with hover support to read the descriptions in the editor.

- `jnotes/application_controller.py` owns the AppKit lifecycle, menu bar and Settings.
- `jnotes/desktop_sheet_and_tray_views.py` implements sheet windows, controls and tray dragging.
- `jnotes/note_and_task_model.py` defines typed records, validation and migration.
- `jnotes/calendar_schedule.py` handles ranges, drag ordering and week layout.
- `jnotes/desktop_task_calendar.py` renders the resizable calendar and handles task interaction.
- `jnotes/calendar_task_editor.py` provides bilingual native task editing.
- `jnotes/window_geometry.py` computes placement, growth and resizing without opening windows.
- `jnotes/json_document_store.py` handles locking, validation and atomic saves.
- `jnotes/first_launch_tutorial.py` supplies the first sticky for each version. Change the release number in `jnotes/__init__.py` and increment the build number in the packaging script when releasing.

Run `.venv/bin/python -m jnotes` from MP2_1 to use the real notebook. For a disposable notebook, use `PYTHONPATH=. .venv/bin/python tests/launch_isolated_visual_session.py` when local tests are available.

## Follow a sticky edit in VS Code

1. Open `App.start` in `application_controller.py`. The line `self.state = self.store.state` gives the controller a second name for the notebook dictionary. It creates no copy.
2. Follow `App.draw` to `Card.show` in `desktop_sheet_and_tray_views.py`. Each card holds one dictionary from the notebook’s `notes` list.
3. Find `textDidChange_`. AppKit calls this method while the user types. Once the input is committed, assigning to `self.note["text"]` updates the notebook in memory.
4. Follow `App.schedule` to `App.save`, then `Store.save` in `json_document_store.py`. The timer lets several keystrokes share a single write. The store checks the notebook, converts it to readable JSON and finishes writing a temporary file before replacing the previous one.

For a calendar example, start with `TaskCalendar.edit` in `desktop_task_calendar.py`. The dialog returns a proposed task to the calendar. Cancel returns `None`, leaving the saved task alone. Saving updates the notebook and redraws the grid. To follow a drag, start with `TaskCalendar.drop` and continue to `move_task` in `calendar_schedule.py`.

## Design references

- [Apple’s macOS design guidance](https://developer.apple.com/design/human-interface-guidelines/designing-for-macos) and [typography](https://developer.apple.com/design/human-interface-guidelines/typography) informed point-based layout, system text, native controls and pointer interaction.
- [Morandi palette](https://x-cmd.com/color/morandi-palette/) supplied paper, ink, sage, mist blue, mauve, taupe, oat and clay. Lighter writing areas use translucent paper over an opaque base.
- [Stickies](https://support.apple.com/en-gb/guide/stickies/stk34871/mac) and [DeskMemo](https://apps.apple.com/us/app/deskmemo/id6755623548) informed paper colors and locking.
- [PyObjC](https://pyobjc.readthedocs.io/en/latest/core/intro.html) exposes AppKit to Python. [Core Graphics window levels](https://developer.apple.com/documentation/coregraphics/cgwindowlevelkey) and [Service Management](https://developer.apple.com/documentation/servicemanagement/smappservice/mainapp) provide native stacking and login integration.

- [Todoist calendar layouts](https://www.todoist.com/help/todoist/features/use-the-calendar-layout-in-todoist-lPHRQTu0o) informed the month and week views, priority accents and task placement.
- [TickTick](https://help.ticktick.com/articles/7055792921664028672) and [Readdle Calendars](https://support.readdle.com/calendars/quick-start-with-tasks/how-to-create-a-new-task) informed drag scheduling. J Notes creates tasks directly on days.
