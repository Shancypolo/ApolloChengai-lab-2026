"""J Notes — menu bar app and desktop window lifecycle."""
from pathlib import Path
import sys
from threading import Thread
from queue import Queue
import traceback

import AppKit as A
import objc
from ServiceManagement import SMAppService

from notebook_storage_and_layout import Store, create
from desktop_notes_checklists_and_tray import (Card, ZH, PAPER, INK, SAGE, button, color, label,
                       panel, place, rect, screens, symbol, tray)


def data_folder():
    if getattr(sys, "frozen", False):
        return Path(A.NSBundle.mainBundle().objectForInfoDictionaryKey_("JNDataDirectory"))
    return Path(__file__).resolve().parents[1] / "UserData"


def alert(title, details, choices):
    A.NSApp.activateIgnoringOtherApps_(True)
    box = A.NSAlert.alloc().init()
    box.setMessageText_(title)
    box.setInformativeText_(details)
    for choice in choices:
        box.addButtonWithTitle_(choice)
    return box.runModal() - A.NSAlertFirstButtonReturn


def login_launch():
    def code(s):
        return int.from_bytes(s.encode("ascii"), "big")
    event = A.NSAppleEventManager.sharedAppleEventManager().currentAppleEvent()
    if event and event.eventID() == code("oapp"):
        data = event.paramDescriptorForKeyword_(code("prdt"))
        return data is not None and data.enumCodeValue() == code("lgit")
    return False


class App(A.NSObject):
    def applicationDidFinishLaunching_(self, notification):
        self.quiet = login_launch()
        self.pending = Queue()
        self.loading = None
        path = data_folder()

        def load():
            try:
                self.pending.put(Store(path))
            except Exception as error:
                self.pending.put(error)

        Thread(target=load, daemon=True).start()
        A.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            .05, self, "loaded:", None, True)
        if not self.quiet:
            self.performSelector_withObject_afterDelay_("progress:", None, .8)

    def progress_(self, sender):
        if hasattr(self, "store"):
            return
        self.loading = A.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            rect(0, 0, 420, 148), A.NSWindowStyleMaskTitled, A.NSBackingStoreBuffered, False)
        w = self.loading
        w.setReleasedWhenClosed_(False)
        w.setTitle_("J Notes")
        v = panel(None, (0, 0, 420, 148), color(PAPER))
        w.setContentView_(v)
        label(v, "Opening MP2_1Prototype/UserData…", (22, 18, 390, 24), 16, .23)
        label(v, "Allow Google Drive folder access if macOS asks.", (22, 49, 384, 21))
        label(v, "若系统提示，请允许访问 Google 云端硬盘文件夹。", (22, 72, 390, 21))
        b = button(v, (290, 101, 108, 34), "Quit / 退出", lambda: A.NSApp.terminate_(None))
        b.setBordered_(True)
        b.setBezelStyle_(A.NSBezelStyleRounded)
        w.center()
        w.makeKeyAndOrderFront_(None)

    def loaded_(self, timer):
        if self.pending.empty():
            return
        timer.invalidate()
        if self.loading:
            self.loading.close()
        result = self.pending.get()
        try:
            if isinstance(result, Exception):
                raise result
            self.start(self.quiet, result)
        except Exception as error:
            traceback.print_exc()
            alert("J Notes", str(error)+"\n"+str(data_folder()), ["OK"])
            A.NSApp.stop_(None)

    @objc.python_method
    def start(self, quiet, store=None):
        self.store = store or Store(data_folder())
        self.state = self.store.state
        self.cards = {}
        self.timer = self.prefs = self.tools = None
        self.status = A.NSStatusBar.systemStatusBar().statusItemWithLength_(A.NSVariableStatusItemLength)
        self.status.button().setImage_(symbol("note.text", "J Notes", 16))
        self.status.button().setToolTip_("J Notes")
        self.menus()
        if self.store.raw is None:
            self.reset()
        else:
            self.draw_tray()
        for note in self.state["notes"]:
            self.draw(note)
        if not self.cards:
            self.new("sticky")
        if not quiet:
            self.settings()

    @objc.python_method
    def tr(self, s):
        return ZH.get(s, s) if self.state["language"] == "zh" else s

    @objc.python_method
    def menus(self):
        def actions():
            menu = A.NSMenu.alloc().initWithTitle_("J Notes")
            for name, action, key in [
                    ("New Sticky Note", "sticky:", "n"), ("New To-Do List", "todo:", "N"),
                    ("Reset Tray Position", "resetTray:", ""), ("Settings", "preferences:", ","),
                    ("Quit J Notes", "terminate:", "q")]:
                if name in ("Reset Tray Position", "Quit J Notes"):
                    menu.addItem_(A.NSMenuItem.separatorItem())
                item = menu.addItemWithTitle_action_keyEquivalent_(self.tr(name), action, key)
                if key != "q":
                    item.setTarget_(self)
            return menu
        self.status.setMenu_(actions())
        main = A.NSMenu.alloc().init()
        commands = actions()
        close = commands.insertItemWithTitle_action_keyEquivalent_atIndex_(
            "关闭设置" if self.state["language"] == "zh" else "Close Settings",
            "closeSettings:", "w", commands.numberOfItems()-2)
        close.setTarget_(self)
        main.addItemWithTitle_action_keyEquivalent_("J Notes", None, "").setSubmenu_(commands)
        edit = A.NSMenu.alloc().initWithTitle_("Edit")
        for name, key in [("undo","z"), ("redo","Z"), ("cut","x"), ("copy","c"),
                          ("paste","v"), ("selectAll","a")]:
            edit.addItemWithTitle_action_keyEquivalent_(name.capitalize(), name+":", key)
        main.addItemWithTitle_action_keyEquivalent_("Edit", None, "").setSubmenu_(edit)
        A.NSApp.setMainMenu_(main)

    @objc.python_method
    def schedule(self):
        if self.timer is None:
            self.timer = A.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
                .25, self, "flush:", None, False)

    def flush_(self, timer):
        self.save()

    @objc.python_method
    def save(self):
        if self.timer:
            self.timer.invalidate()
            self.timer = None
        while True:
            try:
                self.store.save()
                return True
            except (OSError, ValueError) as error:
                if alert(self.tr("Could not save"), str(error),
                         [self.tr("Try Again"), self.tr("Keep Editing")]):
                    return False

    @objc.python_method
    def draw(self, note):
        c = Card.alloc().init()
        self.cards[note["number"]] = c
        c.show(self, note)

    @objc.python_method
    def close_card(self, note):
        c = self.cards.pop(note["number"])
        c.w.makeFirstResponder_(None)
        c.w.close()
        c.w.setContentView_(None)
        c.scroller = c.body = c.fields = c.header = c.edges = None
        c.controls = c.lines = c.row_views = c.add_button = None

    @objc.python_method
    def redraw(self, note):
        self.close_card(note)
        self.draw(note)
        self.save()

    @objc.python_method
    def new(self, kind, origin=None):
        if origin is None:
            left, bottom, width, height = screens()[0]
            height_needed = 260 if kind == "sticky" else 380
            positions = [(left+width-284-276*col, bottom+height-height_needed-24-396*row)
                         for col in range(max(1, int(width//276)))
                         for row in range(max(1, int(height//396)))]
            origin = next((p for p in positions if all(
                p[0]+260 <= n["x"] or p[0] >= n["x"]+n.get("width", 260) or p[1]+height_needed <= n["y"] or
                p[1] >= n["y"]+n.get("height", 260 if n["kind"] == "sticky" else 380)
                for n in self.state["notes"])), None)
            if origin is None:
                offset = 24*(1+len(self.cards)%8)
                origin = positions[0][0]-offset, positions[0][1]-offset
        note = create(self.state, kind, *origin)
        self.draw(note)
        self.save()

    @objc.python_method
    def delete(self, note):
        t = self.tr
        title = t("Delete note" if note["kind"] == "sticky" else "Delete list")
        if alert(f'{title} {note["number"]}?', t("This cannot be undone."),
                 [t("Cancel"), t("Delete")]) == 1:
            self.close_card(note)
            self.state["notes"].remove(note)
            self.save()

    def sticky_(self, sender):
        self.new("sticky")

    def todo_(self, sender):
        self.new("list")

    @objc.python_method
    def draw_tray(self):
        if self.tools:
            self.tools.close()
        self.tools = tray(self)

    @objc.python_method
    def collapse(self):
        m = self.state["tray"]
        m["collapsed"] = not m["collapsed"]
        self.draw_tray()
        self.save()

    @objc.python_method
    def reset(self):
        x, y, width, _ = screens()[0]
        self.state["tray"].update(x=x+(width-236)/2, y=y+24, collapsed=False)
        self.draw_tray()
        self.save()

    def resetTray_(self, sender):
        self.reset()

    def closeSettings_(self, sender):
        if self.prefs and self.prefs.isVisible():
            self.prefs.performClose_(sender)

    def preferences_(self, sender):
        self.settings()

    @objc.python_method
    def settings(self):
        t = self.tr
        if self.prefs is None:
            self.prefs = A.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
                rect(0, 0, 478, 414), A.NSWindowStyleMaskTitled | A.NSWindowStyleMaskClosable |
                A.NSWindowStyleMaskMiniaturizable | A.NSWindowStyleMaskFullSizeContentView,
                A.NSBackingStoreBuffered, False)
            self.prefs.setTitlebarAppearsTransparent_(True)
            self.prefs.setTitleVisibility_(A.NSWindowTitleHidden)
            self.prefs.setMovableByWindowBackground_(True)
            self.prefs.setReleasedWhenClosed_(False)
            self.prefs.setAppearance_(A.NSAppearance.appearanceNamed_(A.NSAppearanceNameAqua))
            self.prefs.center()
        w = self.prefs
        w.setTitle_("J Notes  ·  "+t("Settings"))
        v = panel(None, (0, 0, 478, 414), color(PAPER))
        w.setContentView_(v)
        icon = A.NSImageView.alloc().init()
        icon.setImageScaling_(A.NSImageScaleProportionallyUpOrDown)
        icon.setImage_(A.NSApp.applicationIconImage())
        place(v, icon, (121, 1, 98, 98))
        label(v, "J Notes", (229, 16, 220, 34), 25, A.NSFontWeightSemibold)
        for i, hex_value in enumerate(("DECEBC", "CEB8B4", "A3B18A", "B0B7C6")):
            panel(v, (231+i*29, 56, 22, 20), color(hex_value), 5)
        group = panel(v, (22, 99, 434, 188), color("FFFFFF", .83), 16)
        for y in (64, 128):
            panel(group, (16, y, 402, 1), color(INK, .1))
        label(group, t("Launch at login"), (17, 11, 320, 21), 14, .23)
        service = SMAppService.mainAppService()
        hint = ("Allow J Notes in System Settings → General → Login Items."
                if service.status() == 2 else "Restore the desktop quietly when you sign in.")
        label(group, t(hint), (17, 34, 350, 20), 11, 0, "655F59")
        switch = A.NSSwitch.alloc().init()
        switch.setState_(int(service.status() in (1, 2)))
        switch.setTarget_(self)
        switch.setAction_("login:")
        switch.setAccessibilityLabel_(t("Launch at login"))
        place(group, switch, (373, 20, 45, 26))
        label(group, t("Font size"), (17, 76, 200, 22), 14, .23)
        label(group, t("Applies to all notes and lists."), (17, 98, 250, 20), 12, 0, "655F59")
        label(group, str(self.state["font"])+" pt", (335, 84, 55, 25), 15)
        step = A.NSStepper.alloc().init()
        step.setMinValue_(12)
        step.setMaxValue_(24)
        step.setValueWraps_(False)
        step.setIntegerValue_(self.state["font"])
        step.setTarget_(self)
        step.setAction_("resizeText:")
        step.setAccessibilityLabel_(t("Font size"))
        place(group, step, (391, 81, 22, 30))
        label(group, t("Language"), (17, 148, 180, 24), 14, .23)
        lang = A.NSPopUpButton.alloc().initWithFrame_pullsDown_(rect(264, 143, 153, 31), False)
        lang.addItemsWithTitles_(["English", "简体中文"])
        lang.selectItemAtIndex_(int(self.state["language"] == "zh"))
        lang.setTarget_(self)
        lang.setAction_("language:")
        lang.setAccessibilityLabel_(t("Language"))
        group.addSubview_(lang)
        helper = A.NSTextField.wrappingLabelWithString_(t(
            "Drag either icon from the desktop tray or click it to create a note or list."))
        helper.setTextColor_(color("5D5855"))
        helper.setFont_(A.NSFont.systemFontOfSize_(13))
        place(v, helper, (29, 303, 420, 45))
        for x, title, action in [(22, "Reset Tray Position", self.reset),
                                 (246, "Open Data Folder", self.folder)]:
            b = button(v, (x, 354, 210, 36), t(title), action)
            b.setBordered_(True)
            b.setBezelStyle_(A.NSBezelStyleRounded)
            b.setFont_(A.NSFont.systemFontOfSize_(13))
        A.NSApp.activateIgnoringOtherApps_(True)
        w.makeKeyAndOrderFront_(None)

    @objc.python_method
    def folder(self):
        A.NSWorkspace.sharedWorkspace().openURL_(A.NSURL.fileURLWithPath_(str(data_folder())))

    def login_(self, sender):
        service = SMAppService.mainAppService()
        ok, err = (service.registerAndReturnError_(None) if sender.state()
                   else service.unregisterAndReturnError_(None))
        if not ok:
            alert(self.tr("Could not update login item"), str(err.localizedDescription()), ["OK"])
        self.settings()

    def resizeText_(self, sender):
        self.state["font"] = sender.integerValue()
        for note in self.state["notes"]:
            note.pop("font", None)
        self.refresh()

    def language_(self, sender):
        self.state["language"] = ("en", "zh")[sender.indexOfSelectedItem()]
        self.menus()
        self.refresh()

    @objc.python_method
    def refresh(self):
        for note in self.state["notes"]:
            self.close_card(note)
            self.draw(note)
        self.draw_tray()
        self.save()
        self.settings()

    def applicationDidChangeScreenParameters_(self, notification):
        if hasattr(self, "cards"):
            for note in self.state["notes"]:
                self.close_card(note)
                self.draw(note)
            self.draw_tray()

    def applicationShouldHandleReopen_hasVisibleWindows_(self, app, visible):
        if not hasattr(self, "cards"):
            self.quiet = False
            return True
        if not self.cards:
            self.new("sticky")
        self.settings()
        return True

    def applicationShouldTerminate_(self, sender):
        return A.NSTerminateNow if not hasattr(self, "state") or self.save() else A.NSTerminateCancel


if __name__ == "__main__":
    app = A.NSApplication.sharedApplication()
    app.setActivationPolicy_(A.NSApplicationActivationPolicyAccessory)
    delegate = App.alloc().init()
    app.setDelegate_(delegate)
    app.run()
