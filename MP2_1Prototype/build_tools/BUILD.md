# Building J Notes

## Build and verification

Run `./build_tools/build_macos_disk_image.sh` from the MP2_1Prototype root with Apple command line tools and Python 3.9 on Apple silicon. The script installs local dependencies, runs unit tests, builds the icon, bundles Python and PyObjC, checks the app signature and verifies the DMG. It mounts a temporary HFS+ volume under .build to isolate signing from cloud file metadata. With dependencies present, run `source build_tools/configure_python_environment.sh && python3 tests/capture_and_verify_native_windows.py` in a graphical session to exercise native views with a temporary UserData subdirectory.

## Design references

- [Apple’s macOS design guidance](https://developer.apple.com/design/human-interface-guidelines/designing-for-macos) and [typography](https://developer.apple.com/design/human-interface-guidelines/typography) informed point-based layout, system text, native controls and pointer interaction.
- [Morandi palette](https://x-cmd.com/color/morandi-palette/) supplied paper, ink, sage, mist blue, mauve, taupe, oat and clay. Lighter writing areas use translucent paper over an opaque base.
- [Stickies](https://support.apple.com/en-gb/guide/stickies/stk34871/mac) and [DeskMemo](https://apps.apple.com/us/app/deskmemo/id6755623548) informed paper colors and locking.
- [PyObjC](https://pyobjc.readthedocs.io/en/latest/core/intro.html) exposes AppKit to Python. [Core Graphics window levels](https://developer.apple.com/documentation/coregraphics/cgwindowlevelkey) and [Service Management](https://developer.apple.com/documentation/servicemanagement/smappservice/mainapp) provide native stacking and login integration.

The local tests and design comparisons in `tests/` and `development/` are excluded from Git. When the tests are present the build runs them in a graphical Mac session using a temporary notebook. The installer bundles the absolute path to this prototype’s UserData folder and uses its own application identifier.

The entry point is `source/j_notes_application.py`. Desktop views are in `source/desktop_notes_checklists_and_tray.py`, and storage and window placement are in `source/notebook_storage_and_layout.py`.
