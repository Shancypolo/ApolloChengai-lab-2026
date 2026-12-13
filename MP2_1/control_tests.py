"""Exercise native AppKit controls without sending events to the user's desktop."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import main
import interface
from main import A, App, data_folder
from Quartz import CGWindowLevelForKey, kCGDesktopIconWindowLevelKey


def descendants(view):
    for child in view.subviews():
        yield child
        yield from descendants(child)


def find(window, label):
    return next(v for v in descendants(window.contentView()) if v.toolTip() == label)


def click(window, label):
    find(window, label).performClick_(None)


def drag(view, dx, dy):
    class Pointer:
        pos = A.NSMakePoint(400, 480)

        @classmethod
        def mouseLocation(cls):
            return cls.pos

    with patch.object(interface.A, "NSEvent", Pointer):
        view.mouseDown_(None)
        Pointer.pos = A.NSMakePoint(400+dx, 480+dy)
        view.mouseDragged_(None)
        view.mouseUp_(None)


def handle(w):
    return next(v for v in descendants(w.contentView()) if isinstance(v, interface.Handle))


def run(folder):
    main.data_folder = lambda: Path(folder)
    d = App.alloc().init()
    d.start(True)
    assert not d.prefs
    assert d.status.button().image() is not None
    t = d.tools
    assert CGWindowLevelForKey(kCGDesktopIconWindowLevelKey) < t.level() < A.NSNormalWindowLevel
    assert not t.collectionBehavior() & A.NSWindowCollectionBehaviorCanJoinAllSpaces
    assert len(d.cards) == 1
    c = d.cards[1]
    assert c.w.frame().size == (260, 260)
    assert c.w.level() == t.level()
    assert handle(c.w).frame().size.height == 36
    assert c.w.contentView().layer().cornerRadius() == 12
    assert c.w.isOnActiveSpace()
    c.text.insertText_replacementRange_("中文 👋 English", (0, 0))
    assert "👋" in c.note["text"]
    drag(handle(c.w), -60, -50)
    pos = c.w.frame().origin
    click(c.w, "Lock Position")
    c = d.cards[1]
    drag(handle(c.w), -20, 40)
    assert c.note["locked"] and c.w.frame().origin == pos
    click(c.w, "Unlock Position")
    c = d.cards[1]
    menu = c.color_menu()
    assert menu.numberOfItems() == len(interface.PAPERS)
    assert menu.itemAtIndex_(0).state() == 1
    menu.performActionForItemAtIndex_(2)
    assert c.color_menu().itemAtIndex_(2).state() == 1
    assert c.note["paper"] == "Mist Blue"
    click(c.w, "Larger Text")
    assert c.text.font().pointSize() == 17 and c.font_value.stringValue() == "17"
    click(c.w, "Smaller Text")
    for edge in c.edges.values():
        center = A.NSMakePoint(A.NSMidX(edge.bounds()), A.NSMidY(edge.bounds()))
        point = edge.convertPoint_toView_(center, c.w.contentView().superview())
        assert c.w.contentView().hitTest_(point) == edge, edge.side
    drag(c.edges["lb"], -85, -40)
    assert c.w.frame().size == (345, 300)
    c.text.setString_("word "*180)
    c.textDidChange_(None)
    assert c.frame()[3] > 300, c.frame()
    c.text.setString_("中文 👋 English\n"*30)
    c.textDidChange_(None)
    assert c.frame()[3] > 300
    c.text.setString_("中文 👋 English")
    c.textDidChange_(None)
    drag(find(t, "To-Do List"), 120, 90)
    c = d.cards[2]
    assert c.w.frame().size == (260, 380)
    assert c.w.frame().origin == (390, 206)
    click(c.w, "Add Item")
    assert len(c.fields) == 1
    f = c.fields[0]
    f.setStringValue_("Read chapter 3")
    c.controlTextDidChange_(A.NSNotification.notificationWithName_object_("change", f))
    click(c.w, "Add Item")
    click(c.w, "Mark Complete")
    assert c.fields[1].stringValue() == "Read chapter 3"
    assert c.note["items"][0]["done"]
    click(c.w, "Mark Incomplete")
    assert c.fields[0].stringValue() == "Read chapter 3"
    click(c.w, "Delete Item")
    assert len(c.fields) == 1
    drag(c.edges["r"], 90, 0)
    assert c.frame()[2] == 350
    f = c.fields[0]
    f.setStringValue_("A long wrapped task " * 30)
    c.controlTextDidChange_(A.NSNotification.notificationWithName_object_("change", f))
    assert f.frame().size.height > 100, f.frame()
    assert c.frame()[3] > 380, c.frame()
    assert c.frame()[1] >= c.screen()[1]
    f.setStringValue_("First")
    c.controlTextDidChange_(A.NSNotification.notificationWithName_object_("change", f))
    drag(c.edges["b"], 0, 200)
    for _ in range(10):
        c.add()
    assert c.frame()[3] > 380
    drag(find(t, "Sticky Note"), 10, 40)
    assert d.cards[3].note["kind"] == "sticky"
    with patch.object(main, "alert", return_value=0) as confirm:
        click(d.cards[3].w, "Delete")
        assert confirm.called and len(d.cards) == 3
    with patch.object(main, "alert", return_value=1):
        click(d.cards[2].w, "Delete")
    click(t, "Sticky Note")
    assert d.cards[2].note["kind"] == "sticky"
    drag(handle(t), 50, 50)
    click(t, "Collapse Tray")
    assert d.tools.frame().size.width == 68
    click(d.tools, "Expand Tray")
    click(d.tools, "Settings")
    assert d.prefs.level() == A.NSNormalWindowLevel
    controls = list(descendants(d.prefs.contentView()))
    lang = next(v for v in controls if isinstance(v, A.NSPopUpButton))
    lang.selectItemAtIndex_(1)
    lang.sendAction_to_(lang.action(), lang.target())
    assert d.prefs.title().endswith("设置")
    step = next(v for v in descendants(d.prefs.contentView()) if isinstance(v, A.NSStepper))
    step.setIntegerValue_(22)
    step.sendAction_to_(step.action(), step.target())
    assert d.cards[1].text.font().pointSize() == 22
    d.closeSettings_(None)
    assert not d.prefs.isVisible() and d.tools.isVisible()
    assert d.save()
    d.store.close()
    restored = main.Store(folder)
    assert restored.state == d.state
    assert restored.state["notes"][0]["width"] == 345
    assert restored.state["notes"][0]["text"] == "中文 👋 English"
    restored.close()
    print("Native control checks passed")


if __name__ == "__main__":
    app = A.NSApplication.sharedApplication()
    app.setActivationPolicy_(A.NSApplicationActivationPolicyAccessory)
    with TemporaryDirectory(dir=data_folder()) as folder:
        run(folder)
