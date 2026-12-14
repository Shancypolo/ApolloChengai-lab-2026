#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
mkdir -p .build/tmp .build/image UserData
source ./build_tools/configure_python_environment.sh
mount="$PWD/.build/volume"
mkdir -p "$mount"
hdiutil create -ov -size 200m -fs HFS+ -volname JNotesBuild .build/workspace.dmg
hdiutil attach -nobrowse -mountpoint "$mount" .build/workspace.dmg
trap 'hdiutil detach "$mount"' EXIT
export PYINSTALLER_CONFIG_DIR="$mount/cache"
if [[ ! -d .build/deps/PyInstaller ]]; then
  python3 -m pip install --disable-pip-version-check --no-cache-dir --target .build/deps -r build_tools/requirements.txt
fi
python3 build_tools/render_j_notes_icon.py
if [[ -f tests/test_notebook_storage_and_layout.py ]]; then
  python3 -m unittest discover -s tests -v
  python3 tests/capture_and_verify_native_windows.py
  python3 tests/exercise_desktop_controls.py
fi
python3 -m PyInstaller --noconfirm --windowed --name "J Notes Prototype" --workpath .build/work --specpath .build --distpath .build/volume/dist --icon "$PWD/.build/JNotes.icns" --osx-bundle-identifier com.apollocheng.jnotes.prototype source/j_notes_application.py
app=".build/volume/dist/J Notes Prototype.app"
python3 - <<'PY'
import plistlib
from pathlib import Path
path = Path(".build/volume/dist/J Notes Prototype.app/Contents/Info.plist")
info = plistlib.loads(path.read_bytes())
info.update(LSUIElement=True, LSMinimumSystemVersion="13.0", CFBundleShortVersionString="1.2.0",
            NSFileProviderDomainUsageDescription="J Notes reads and saves notes and settings only in MP2_1Prototype/UserData in Google Drive.",
            CFBundleVersion="6", CFBundleDisplayName="J Notes Prototype", NSHighResolutionCapable=True,
            CFBundleLocalizations=["en", "zh-Hans"], JNDataDirectory=str(Path("UserData").resolve()))
path.write_bytes(plistlib.dumps(info))
PY
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
stage="$(mktemp -d "$PWD/.build/volume/stage.XXXXXX")"
ditto "$app" "$stage/J Notes Prototype.app"
ln -s /Applications "$stage/Applications"
hdiutil create -ov -volname "J Notes Prototype" -format UDZO -fs HFS+ -srcfolder "$stage" "J Notes.dmg"
codesign --force --sign - "J Notes.dmg"
hdiutil verify "J Notes.dmg"
