# J Notes Prototype 1.2.0

This version includes sticky notes and checklists. It uses a separate notebook from J Notes.

## Install

1. Open **J Notes.dmg** and drag **J Notes Prototype** into **Applications**.
2. Eject the disk image and open **J Notes Prototype**. Allow access to the Google Drive folder if prompted.

Keep **MP2_1Prototype** in its original location. The installed app saves to **UserData/J Notes.json** inside this folder. If you move the folder or copy it to another Mac, [rebuild the installer](build_tools/BUILD.md) from the new location.

## Use the desktop tray

- **Create** a sticky or checklist by dragging its icon onto the desktop. Click the icon for automatic placement. If the desktop is empty, opening J Notes creates a sticky.
- **Write** by clicking inside a sticky. For a checklist, click **Add Item** and press Return for another task. Check a circle to move the task to the bottom. Uncheck it to restore its original position. The × removes a task.
- **Move** a sheet by dragging its numbered bar. Click the lock to keep it in place.
- **Customize** a sheet from its top bar. Click the color circle to choose a paper color. Use **−** and **+** beside the font size to adjust that sheet. Click the trash can to delete it after confirmation.
- **Resize** by dragging any edge or corner. Sheets grow taller as you type or add tasks, then scroll when they reach the available screen height.
- **Move the tray** by its six dots. Click the chevron to collapse or expand it. If you lose it, choose **Reset Tray Position** from the menu bar.
- **Open Settings** with the gear or menu bar icon to change text size, switch between English and 简体中文, or launch at login.

## Your data

J Notes saves automatically. Choose **Open Data Folder** in Settings to find the readable, unencrypted JSON file. Quit J Notes before copying that file as a backup.
