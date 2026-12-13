"""J Notes — menu bar app and desktop window lifecycle."""
from pathlib import Path
import sys
from threading import Thread
from queue import Queue
import traceback

import AppKit as A
import objc
from ServiceManagement import SMAppService

from typing import Optional
from . import __version__
from .first_launch_tutorial import TUTORIAL_TEXT, needs_tutorial
from .json_document_store import Store
from .desktop_task_calendar import TaskCalendar
from .calendar_task_editor import TRANSLATIONS
from .note_and_task_model import Notebook, Sheet, SheetKind, create
from .window_geometry import Point, available_origin
from .desktop_sheet_and_tray_views import (Card, ZH, PAPER, INK, SAGE, button, color, label,
                       panel, place, rect, screens, symbol, tray, layout_resize_edges)


def data_folder() -> Path:
    """Resolve the build-time UserData location or the folder beside the source package."""
    if getattr(sys, "frozen", False):
        return Path(A.NSBundle.mainBundle().objectForInfoDictionaryKey_("JNDataDirectory"))
    return Path(__file__).resolve().parents[1] / "UserData"


def alert(title, details, choices):
    """Show a native confirmation and return the zero-based index of the chosen button."""
    A.NSApp.activateIgnoringOtherApps_(True)
    box = A.NSAlert.alloc().init()
    box.setMessageText_(title)
    box.setInformativeText_(details)
    for choice in choices:
        box.addButtonWithTitle_(choice)
    return box.runModal() - A.NSAlertFirstButtonReturn


def login_launch() -> bool:
    """Read the Apple open-application event to distinguish a login item from a manual launch."""
    def code(s):
        """Convert a four-character Apple event identifier to its integer representation."""
        return int.from_bytes(s.encode("ascii"), "big")
    event = A.NSAppleEventManager.sharedAppleEventManager().currentAppleEvent()
    if event and event.eventID() == code("oapp"):
        data = event.paramDescriptorForKeyword_(code("prdt"))
        return data is not None and data.enumCodeValue() == code("lgit")
    return False


class App(A.NSObject):
    """Coordinate menu commands, desktop sheets, settings and a single shared notebook."""
    state: Notebook
    """Shared editable document loaded by the background reader."""

    cards: dict[int, Card]
    """Active AppKit controllers indexed by reusable sheet number."""

    def applicationDidFinishLaunching_(self, notification):
        """Load the notebook off the main thread so cloud permission prompts cannot block AppKit."""
        self.quiet = login_launch()
        self.pending = Queue()
        self.loading = None
        path = data_folder()

        def load():
            """Send a store or its startup error to the main thread through the queue."""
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
        """Show a bilingual progress window if folder access takes longer than expected."""
        if hasattr(self, "store"):
            return
        self.loading = A.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            rect(0, 0, 420, 148), A.NSWindowStyleMaskTitled, A.NSBackingStoreBuffered, False)
        w = self.loading
        w.setReleasedWhenClosed_(False)
        w.setTitle_("J Notes")
        v = panel(None, (0, 0, 420, 148), color(PAPER))
        w.setContentView_(v)
        label(v, "Opening MP2_1/UserData…", (22, 18, 390, 24), 16, .23)
        label(v, "Allow Google Drive folder access if macOS asks.", (22, 49, 384, 21))
        label(v, "若系统提示，请允许访问 Google 云端硬盘文件夹。", (22, 72, 390, 21))
        b = button(v, (290, 101, 108, 34), "Quit / 退出", lambda: A.NSApp.terminate_(None))
        b.setBordered_(True)
        b.setBezelStyle_(A.NSBezelStyleRounded)
        w.center()
        w.makeKeyAndOrderFront_(None)

    def loaded_(self, timer):
        """Poll the worker result on the main thread and finish startup or explain the failure."""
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
    def start(self, quiet: bool, store: Optional[Store] = None) -> None:
        """Restore sheets and introduce the current version once, suppressing Settings at login."""
        self.store = store or Store(data_folder())
        # Both names refer to the same dictionary. Saving the store includes
        # edits from every window, even when a different window requests a save.
        self.state = self.store.state
        self.cards = {}
        self.planner = None
        self.timer = self.prefs = self.tools = None
        self.status = A.NSStatusBar.systemStatusBar().statusItemWithLength_(A.NSVariableStatusItemLength)
        self.status.button().setImage_(symbol("note.text", "J Notes", 16))
        self.status.button().setToolTip_("J Notes")
        self.menus()
        first_launch = self.store.raw is None
        if first_launch:
            self.reset(save=False)
        else:
            self.draw_tray()
        for note in self.state["notes"]:
            self.draw(note)
        if needs_tutorial(self.state):
            # The marker and editable sticky are committed in the same JSON write.
            self.state.setdefault("tutorial_versions", []).append(__version__)
            self.new("sticky", text=TUTORIAL_TEXT)
        elif not self.cards:
            self.new("sticky")
        if self.state["calendar"]["visible"]:
            self.open_tool("calendar")
        if not quiet:
            self.settings()

    @objc.python_method
    def tr(self, s: str) -> str:
        """Translate an interface string using the current language, falling back to English."""
        return ZH.get(s, TRANSLATIONS.get(s,s)) if self.state["language"] == "zh" else s

    @objc.python_method
    def menus(self):
        """Install localized menu bar actions and native text-editing shortcuts."""
        def actions():
            """Build a fresh menu for each AppKit owner because menu items cannot share parents."""
            menu = A.NSMenu.alloc().initWithTitle_("J Notes")
            for name, action, key in [
                    ("New Sticky Note", "sticky:", "n"), ("Show Calendar", "calendarAction:", "N"),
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
        """Coalesce text edits into one save per quarter second."""
        if self.timer is None:
            self.timer = A.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
                .25, self, "flush:", None, False)

    def flush_(self, timer):
        """Persist pending edits when the one-shot timer fires."""
        self.save()

    @objc.python_method
    def save(self) -> bool:
        """Flush pending edits and report whether quitting can proceed without data loss."""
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
    def draw(self, note: Sheet) -> None:
        """Attach one sheet controller to the shared record and display its panel."""
        c = Card.alloc().init()
        self.cards[note["number"]] = c
        c.show(self, note)

    @objc.python_method
    def close_card(self, note: Sheet) -> None:
        """End editing and release the panel and its callback references, retaining the record."""
        c = self.cards.pop(note["number"])
        c.w.makeFirstResponder_(None)
        c.w.close()
        c.w.setContentView_(None)
        c.scroller = c.body = c.header = c.edges = None
        c.controls = None

    @objc.python_method
    def redraw(self, note: Sheet) -> None:
        """Replace a single sheet after its appearance or lock changes and save it."""
        self.close_card(note)
        self.draw(note)
        self.save()

    @objc.python_method
    def new(self, kind: SheetKind, origin: Optional[Point] = None, text: str = "") -> None:
        """Add a sheet at a drop point or the next free position, then save its initial content."""
        if origin is None:
            origin = available_origin(kind, self.state["notes"], screens()[0])
        note = create(self.state, kind, *origin)
        if kind == "sticky":
            note["text"] = text
        self.draw(note)
        self.save()

    @objc.python_method
    def delete(self, note: Sheet) -> None:
        """Confirm permanent removal before closing a sheet and freeing its number."""
        t = self.tr
        title = t("Delete note")
        if alert(f'{title} {note["number"]}?', t("This cannot be undone."),
                 [t("Cancel"), t("Delete")]) == 1:
            self.close_card(note)
            self.state["notes"].remove(note)
            self.save()

    def sticky_(self, sender):
        """Create a blank sticky from a menu command."""
        self.new("sticky")

    @objc.python_method
    def calendar_size(self):
        """Clamp the last calendar size to the main display before showing a preview."""
        state = self.state["calendar"]
        _, _, width, height = screens()[0]
        return min(width,max(770,state["width"])), min(height,max(460,state["height"]))

    @objc.python_method
    def open_tool(self, kind, origin=None):
        """Create a sticky or reveal the single persistent desktop calendar."""
        if kind == "sticky":
            self.new("sticky", origin)
            return
        if self.planner is not None and (origin is None or self.planner.model["locked"]):
            self.planner.w.orderFrontRegardless()
            return
        if self.planner is not None:
            self.planner.close(False)
        self.planner = TaskCalendar.alloc().init()
        self.planner.show(self,origin)
        self.save()

    def calendarAction_(self, sender):
        """Reveal the task calendar from the menu bar."""
        self.open_tool("calendar")

    @objc.python_method
    def draw_tray(self):
        """Replace the tray at its stored position using the current language and collapse state."""
        if self.tools:
            self.tools.close()
        self.tools = tray(self)

    @objc.python_method
    def collapse(self):
        """Toggle compact mode and save the new tray state."""
        m = self.state["tray"]
        m["collapsed"] = not m["collapsed"]
        self.draw_tray()
        self.save()

    @objc.python_method
    def reset(self, save: bool = True) -> None:
        """Center the expanded tray near the bottom, optionally deferring the first save."""
        x, y, width, _ = screens()[0]
        self.state["tray"].update(x=x+(width-236)/2, y=y+24, collapsed=False)
        self.draw_tray()
        if save:
            self.save()

    def resetTray_(self, sender):
        """Restore the tray when the user chooses Reset Tray Position."""
        self.reset()

    def closeSettings_(self, sender):
        """Handle Command-W without closing desktop sheets."""
        if self.prefs and self.prefs.isVisible():
            self.prefs.performClose_(sender)

    def preferences_(self, sender):
        """Bring Settings forward from the menu bar."""
        self.settings()

    @objc.python_method
    def settings(self):
        """Build the language, font and login controls in a reusable normal-level window."""
        t = self.tr
        if self.prefs is None:
            self.prefs = A.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
                rect(0, 0, 478, 478), A.NSWindowStyleMaskTitled | A.NSWindowStyleMaskClosable |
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
        v = panel(None, (0, 0, 478, 478), color(PAPER))
        w.setContentView_(v)
        icon = A.NSImageView.alloc().init()
        icon.setImageScaling_(A.NSImageScaleProportionallyUpOrDown)
        icon.setImage_(A.NSApp.applicationIconImage())
        place(v, icon, (121, 1, 98, 98))
        label(v, "J Notes", (229, 16, 220, 34), 25, A.NSFontWeightSemibold)
        for i, hex_value in enumerate(("DECEBC", "CEB8B4", "A3B18A", "B0B7C6")):
            panel(v, (231+i*29, 56, 22, 20), color(hex_value), 5)
        group = panel(v, (22, 99, 434, 252), color("FFFFFF", .83), 16)
        for y in (64, 128, 188):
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
        label(group, t("Applies to notes and calendar tasks."), (17, 98, 250, 20), 12, 0, "655F59")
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
        label(group, t("Easy resizing"), (17, 199, 320, 21), 14, .23)
        label(group, t("Wider drag targets along edges and corners."),
              (17, 222, 350, 20), 12, 0, "655F59")
        resize_switch = A.NSSwitch.alloc().init()
        resize_switch.setState_(int(self.state.get("easy_resize", True)))
        resize_switch.setTarget_(self)
        resize_switch.setAction_("easyResize:")
        resize_switch.setAccessibilityLabel_(t("Easy resizing"))
        place(group, resize_switch, (373, 207, 45, 26))
        helper = A.NSTextField.wrappingLabelWithString_(t(
            "Use the desktop tray to create a sticky or open your task calendar."))
        helper.setTextColor_(color("5D5855"))
        helper.setFont_(A.NSFont.systemFontOfSize_(13))
        place(v, helper, (29, 367, 420, 45))
        for x, title, action in [(22, "Reset Tray Position", self.reset),
                                 (246, "Open Data Folder", self.folder)]:
            b = button(v, (x, 418, 210, 36), t(title), action)
            b.setBordered_(True)
            b.setBezelStyle_(A.NSBezelStyleRounded)
            b.setFont_(A.NSFont.systemFontOfSize_(13))
        A.NSApp.activateIgnoringOtherApps_(True)
        w.makeKeyAndOrderFront_(None)

    @objc.python_method
    def folder(self):
        """Reveal the notebook directory in Finder."""
        A.NSWorkspace.sharedWorkspace().openURL_(A.NSURL.fileURLWithPath_(str(data_folder())))

    def login_(self, sender):
        """Request or revoke login registration and display any macOS error."""
        service = SMAppService.mainAppService()
        ok, err = (service.registerAndReturnError_(None) if sender.state()
                   else service.unregisterAndReturnError_(None))
        if not ok:
            alert(self.tr("Could not update login item"), str(err.localizedDescription()), ["OK"])
        self.settings()

    def easyResize_(self, sender):
        """Change every handle immediately without interrupting a text edit."""
        self.state["easy_resize"] = bool(sender.state())
        for card in self.cards.values():
            layout_resize_edges(card)
        if self.planner:
            layout_resize_edges(self.planner)
        self.save()

    def resizeText_(self, sender):
        """Apply a new global font size and clear individual sheet overrides."""
        self.state["font"] = sender.integerValue()
        self.state["calendar"]["font"] = self.state["font"]
        for note in self.state["notes"]:
            note.pop("font", None)
        self.refresh()

    def language_(self, sender):
        """Switch the interface language while preserving user-entered text."""
        self.state["language"] = ("en", "zh")[sender.indexOfSelectedItem()]
        self.menus()
        self.refresh()

    @objc.python_method
    def refresh(self):
        """Rebuild all views after a global setting changes."""
        for note in self.state["notes"]:
            self.close_card(note)
            self.draw(note)
        self.draw_tray()
        if self.planner:
            self.planner.render()
        self.save()
        self.settings()

    def applicationDidChangeScreenParameters_(self, notification):
        """Refit visible sheets and the tray after a display is added or removed."""
        if hasattr(self, "cards"):
            for note in self.state["notes"]:
                self.close_card(note)
                self.draw(note)
            self.draw_tray()
            if self.planner:
                self.planner.close(False)
                self.open_tool("calendar")

    def applicationShouldHandleReopen_hasVisibleWindows_(self, app, visible):
        """Open Settings on reactivation and supply blank paper if all sheets were deleted."""
        if not hasattr(self, "cards"):
            self.quiet = False
            return True
        if not self.cards:
            self.new("sticky")
        self.settings()
        return True

    def applicationShouldTerminate_(self, sender):
        """Cancel termination if edits could not be saved."""
        return A.NSTerminateNow if not hasattr(self, "state") or self.save() else A.NSTerminateCancel


def run() -> None:
    """Run the AppKit event loop as a menu bar application."""
    app = A.NSApplication.sharedApplication()
    app.setActivationPolicy_(A.NSApplicationActivationPolicyAccessory)
    delegate = App.alloc().init()
    app.setDelegate_(delegate)
    app.run()
