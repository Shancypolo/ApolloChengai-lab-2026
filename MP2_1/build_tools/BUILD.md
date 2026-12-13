# Building J Notes

## Build and verification

From **MP2_1** on an Apple silicon Mac with Python 3.9 and Apple Command Line Tools, run the following in Terminal.

```sh
./build_tools/build_macos_disk_image.sh
```

The script installs dependencies under `.build`, builds the icon, bundles Python and PyObjC, checks the local signature and verifies `J Notes.dmg`. It mounts a temporary HFS+ volume under `.build` so cloud file metadata stays out of the signature. The installer remembers the absolute path to this checkout’s UserData directory.

When the local `tests` folder is present, the script runs unit tests, isolated AppKit checks and version upgrade tests before packaging. The tests require a signed-in graphical Mac session. Tests and design comparisons are local development materials excluded from Git. Building from a checkout without those folders skips these checks.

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

After installing the build dependencies, run `source build_tools/configure_python_environment.sh` and then `python3 -m jnotes` from MP2_1 to use the real notebook. For a disposable notebook, use `python3 tests/launch_isolated_visual_session.py` when local tests are available.

## Design references

- [Apple’s macOS design guidance](https://developer.apple.com/design/human-interface-guidelines/designing-for-macos) and [typography](https://developer.apple.com/design/human-interface-guidelines/typography) informed point-based layout, system text, native controls and pointer interaction.
- [Morandi palette](https://x-cmd.com/color/morandi-palette/) supplied paper, ink, sage, mist blue, mauve, taupe, oat and clay. Lighter writing areas use translucent paper over an opaque base.
- [Stickies](https://support.apple.com/en-gb/guide/stickies/stk34871/mac) and [DeskMemo](https://apps.apple.com/us/app/deskmemo/id6755623548) informed paper colors and locking.
- [PyObjC](https://pyobjc.readthedocs.io/en/latest/core/intro.html) exposes AppKit to Python. [Core Graphics window levels](https://developer.apple.com/documentation/coregraphics/cgwindowlevelkey) and [Service Management](https://developer.apple.com/documentation/servicemanagement/smappservice/mainapp) provide native stacking and login integration.

- [Todoist calendar layouts](https://www.todoist.com/help/todoist/features/use-the-calendar-layout-in-todoist-lPHRQTu0o) informed the month and week views, priority accents and completed-task visibility.
- [TickTick](https://help.ticktick.com/articles/7055792921664028672) and [Readdle Calendars](https://support.readdle.com/calendars/quick-start-with-tasks/how-to-create-a-new-task) informed drag scheduling. J Notes creates tasks directly on days.
