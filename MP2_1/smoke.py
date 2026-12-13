import tempfile
import main
from main import A, App, data_folder
from pathlib import Path

def capture(window, name):
    view = window.contentView()
    window.display()
    bitmap = view.bitmapImageRepForCachingDisplayInRect_(view.bounds())
    view.cacheDisplayInRect_toBitmapImageRep_(view.bounds(), bitmap)
    bitmap.representationUsingType_properties_(A.NSBitmapImageFileTypePNG, {}).writeToFile_atomically_(".build/"+name+".png", True)

app = A.NSApplication.sharedApplication()
app.setActivationPolicy_(A.NSApplicationActivationPolicyAccessory)
app.setApplicationIconImage_(A.NSImage.alloc().initWithContentsOfFile_(".build/JNotes.icns"))
with tempfile.TemporaryDirectory(dir=data_folder()) as folder:
    main.data_folder = lambda: Path(folder)
    d = App.alloc().init()
    d.start(False)
    assert len(d.cards) == 1
    capture(d.prefs, "settings")
    capture(d.tools, "tray")
    c = d.cards[1]
    c.text.setString_("Hello, world\nMonday at 10")
    c.textDidChange_(None)
    capture(c.w, "sticky")
    d.new("list")
    c = d.cards[2]
    c.add()
    c.note["items"][0]["text"] = "Call Sam"
    c.add()
    c.note["items"][1]["text"] = "Read chapter 3"
    c.check(0)
    capture(c.w,"todo")
    assert c.note["items"][0]["done"]
    c.remove(0)
    c.lock()
    d.collapse()
    d.state["language"] = "zh"
    d.refresh()
    capture(d.prefs, "zh")
    d.store.close()
    s = main.Store(folder)
    assert s.state == d.state
    s.close()
    print("Native smoke test passed")
