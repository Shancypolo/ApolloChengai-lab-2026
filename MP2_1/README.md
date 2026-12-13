# J Notes

J Notes keeps sticky notes and a task calendar on your Mac desktop.

[Open the installer](J%20Notes.dmg) · [Build from source](BUILD.md)

## Install or update

1. Quit any running copy of J Notes from the menu bar. Open **J Notes.dmg** and drag **J Notes** into **Applications**. Choose **Replace** if you’re updating.
2. Eject the disk image. Open **J Notes** from Applications and allow access to the Google Drive folder if prompted.

Keep **MP2_1** in its original location. The installed app looks there for **UserData/J Notes.json**. If you moved the folder or copied it to another Mac, [rebuild the installer](BUILD.md) from the new location.

## First launch of each version

To switch languages, open **Settings → Language** (设置 → 语言) and choose **English** or **简体中文**.

Each new version adds one tutorial sticky next to your existing sheets. Edit or delete it like any other sticky. It won’t come back until a new version runs.

## Use the desktop tray

- Drag a sticky or calendar from the tray, or click its icon. There’s one shared calendar. Closing it keeps your tasks.
- Click inside a sticky to write. Use the trash can to delete it after confirmation.
- Drag the top bar to move a window and click the lock to hold its position. Hover over an edge or corner until the resize arrows appear, then drag. **Settings → Easy resizing** is on by default. Turn it off for narrower drag targets. Crowded windows grow vertically, then scroll.
- Use the color circle to choose paper and **− / +** to change that window’s text size. Changing the size in **Settings** resets all windows to that size.
- Drag the six dots to move the tray. Click the chevron to collapse it. The menu bar offers **Reset Tray Position** and **Show Calendar**.
- Open **Settings** from the gear or menu bar to change language or enable quiet launch at login.

## Plan tasks

1. Choose **Month** or **Week** and use the arrows to navigate. Click a day, type a task and press **Save**. The day becomes its due date. Time is optional.
2. Choose **High** (red), **Mid** (amber) or **Low** (teal, the default). Tasks appear by priority, then time, with untimed tasks last in each group.
3. For a multi-day bar, select **Start date** and **End date**. Clear **Due date** unless you also want a ◆ deadline. End alone runs from today through the end date, then stays on the end date. Start requires end. Every task needs a due date or an end date.
4. Drag to another day to change the due date. With no due date, the entire range moves by the same number of days, fixing its start. Within a day, drop above or below the middle of another task to adopt its priority and place yours before or after it.
5. Click a circle to finish or reopen a task. Finished tasks stay visible below active tasks. Click a title to edit or delete the task. Hover to read a long title.

## Your data

J Notes automatically saves plain, unencrypted JSON. Choose **Open Data Folder** in Settings. Quit before copying the file for backup.

Before upgrading from 1.x, keep a backup inside **UserData** if you might switch back. Version 2 converts nonempty checklist rows to tasks due on the upgrade day and keeps their completion status. Older versions cannot read the new format.
