#!/bin/zsh
set -eu
cd "$(dirname "$0")"
mkdir -p .build/tmp .build/image UserData
source environment.sh
mount="$PWD/.build/volume"
mkdir -p "$mount"
hdiutil create -ov -size 200m -fs HFS+ -volname JNotesBuild .build/workspace.dmg
hdiutil attach -nobrowse -mountpoint "$mount" .build/workspace.dmg
trap 'hdiutil detach "$mount"' EXIT
export PYINSTALLER_CONFIG_DIR="$mount/cache"
if [[ ! -d .build/deps/PyInstaller ]]; then
  python3 -m pip install --disable-pip-version-check --no-cache-dir --target .build/deps -r requirements.txt
fi
python3 -m unittest -v
python3 icon.py
python3 smoke.py
python3 control_tests.py
python3 -m PyInstaller --noconfirm --windowed --name "J Notes" --workpath .build/work --specpath .build --distpath .build/volume/dist --icon "$PWD/.build/JNotes.icns" --osx-bundle-identifier com.apollocheng.jnotes main.py
app=".build/volume/dist/J Notes.app"
python3 - <<'PY'
import plistlib
from pathlib import Path
path = Path(".build/volume/dist/J Notes.app/Contents/Info.plist")
info = plistlib.loads(path.read_bytes())
info.update(LSUIElement=True, LSMinimumSystemVersion="13.0", CFBundleShortVersionString="1.2.0",
            NSFileProviderDomainUsageDescription="J Notes reads and saves notes and settings only in MP2_1/UserData in Google Drive.",
            CFBundleVersion="6", CFBundleDisplayName="J Notes", NSHighResolutionCapable=True,
            CFBundleLocalizations=["en", "zh-Hans"], JNDataDirectory=str(Path("UserData").resolve()))
path.write_bytes(plistlib.dumps(info))
PY
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
stage="$(mktemp -d "$PWD/.build/volume/stage.XXXXXX")"
ditto "$app" "$stage/J Notes.app"
ln -s /Applications "$stage/Applications"
hdiutil create -ov -volname "J Notes" -format UDZO -fs HFS+ -srcfolder "$stage" "J Notes.dmg"
codesign --force --sign - "J Notes.dmg"
hdiutil verify "J Notes.dmg"
