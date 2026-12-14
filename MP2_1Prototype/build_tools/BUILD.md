# Building J Notes Prototype on macOS

Build on the Mac where you plan to use the app. These steps cover **Intel and Apple silicon Macs running macOS 13 or later**. The build records the full path to `MP2_1Prototype/UserData`. Choose a permanent, writable location for the project before you start. Rebuild and reinstall if you move it or switch Macs.

## 1. Prepare the Mac

- Download or clone the project. If you downloaded a ZIP, extract it first. Keep the entire `MP2_1Prototype` folder together.
- In Terminal, run `xcode-select -p`. If it reports no developer tools, run `xcode-select --install` and finish [Apple’s installation](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools/) before continuing.
- Use Python 3.9 with pip if already installed. For a fresh setup, the [Python 3.12 macOS universal2 installer](https://www.python.org/downloads/release/python-31210/) supports both processor types. Open a new Terminal window after installing.
- Allow internet access for the first build. The script downloads its own dependencies. No global PyObjC or PyInstaller installation is needed.

## 2. Build the disk image

In Terminal, type `cd ` with a trailing space, drag the **MP2_1Prototype** folder from Finder into Terminal, and press Return. Run these commands from that folder.

```sh
python3 -c 'import platform, sys; print(sys.version, platform.machine())'
python3 -m pip --version
```

Check for `arm64` on Apple silicon or `x86_64` on Intel. [PyInstaller targets the running Python architecture](https://pyinstaller.org/en/stable/feature-notes.html#macos-multi-arch-support). If an Apple silicon Mac reports `x86_64`, reopen Terminal without Rosetta and use a native or universal2 Python.

If `python3` selects a different version and you installed Python 3.12, run `python3.12 -m venv .build/venv` followed by `source .build/venv/bin/activate` in the same Terminal window. The script will use that environment’s `python3`.

```sh
zsh build_tools/build_macos_disk_image.sh
```

The build replaces **MP2_1Prototype/J Notes.dmg**. It creates a temporary volume under `.build`, installs packages from `build_tools/requirements.txt`, bundles Python and the app resources, checks the local signature and verifies the disk image. Look for **checksum of "J Notes.dmg" is VALID**. The app is ad hoc signed for local use and has no Apple notarization.

## 3. Install and check

Quit any running copy of **J Notes Prototype**. Run `open "J Notes.dmg"`, drag **J Notes Prototype** to **Applications**, eject the disk image and launch the app from Applications. In Settings, choose **Open Data Folder** and confirm it opens this project’s `UserData` folder. The installer contains no personal notes.

## Troubleshooting

- **Missing package or incompatible architecture** — Check the Python version and processor above. If you copied the project from another Mac or changed Python versions, move the old `.build` folder aside after the build has exited and its temporary disk has ejected. Rebuild with a fresh environment. Keep `UserData` in place.
- **Cannot mount or write the disk image** — Check free space and folder permissions. If a failed build left **JNotesBuild** mounted, eject it in Finder before retrying.
- **Native checks fail** — Local copies with `tests/` run AppKit checks in a signed-in graphical Mac session using temporary notebooks. Git checkouts omit these local tests and design comparisons.

## Design references

- [Apple’s macOS design guidance](https://developer.apple.com/design/human-interface-guidelines/designing-for-macos) and [typography](https://developer.apple.com/design/human-interface-guidelines/typography) informed point-based layout, system text, native controls and pointer interaction.
- [Morandi palette](https://x-cmd.com/color/morandi-palette/) supplied paper, ink, sage, mist blue, mauve, taupe, oat and clay. Lighter writing areas use translucent paper over an opaque base.
- [Stickies](https://support.apple.com/en-gb/guide/stickies/stk34871/mac) and [DeskMemo](https://apps.apple.com/us/app/deskmemo/id6755623548) informed paper colors and locking.
- [PyObjC](https://pyobjc.readthedocs.io/en/latest/core/intro.html) exposes AppKit to Python. [Core Graphics window levels](https://developer.apple.com/documentation/coregraphics/cgwindowlevelkey) and [Service Management](https://developer.apple.com/documentation/servicemanagement/smappservice/mainapp) provide native stacking and login integration.

The entry point is `source/j_notes_application.py`. Desktop views are in `source/desktop_notes_checklists_and_tray.py`, and storage and window placement are in `source/notebook_storage_and_layout.py`.
