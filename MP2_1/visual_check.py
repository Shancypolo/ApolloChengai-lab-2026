"""Expose the same views to accessibility tools using a regular test process."""
from pathlib import Path
from tempfile import TemporaryDirectory
import main
from main import A, App, data_folder
from Quartz import CGWindowLevelForKey, kCGDesktopIconWindowLevelKey

with TemporaryDirectory(dir=data_folder()) as folder:
    main.data_folder = lambda: Path(folder)
    app = A.NSApplication.sharedApplication()
    app.setActivationPolicy_(A.NSApplicationActivationPolicyRegular)
    app.setApplicationIconImage_(A.NSImage.alloc().initWithContentsOfFile_(".build/JNotes.icns"))
    d = App.alloc().init()
    app.setDelegate_(d)
    assert CGWindowLevelForKey(kCGDesktopIconWindowLevelKey) < A.NSNormalWindowLevel-1
    class Inspector(A.NSObject):
        def inspect_(self, timer):
            if not hasattr(d, 'prefs') or not d.prefs:
                return
            timer.invalidate()
            for window in [d.tools, d.cards[1].w, d.prefs]:
                print(window.title(), window.isVisible(), window.frame(), window.level(), window.isOnActiveSpace(), window.occlusionState())
            print("App", app.isActive(), app.isHidden(), app.activationPolicy())
    inspector = Inspector.alloc().init()
    timer = A.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(1, inspector, 'inspect:', None, True)
    app.run()
