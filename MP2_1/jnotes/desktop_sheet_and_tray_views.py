"""Native AppKit views, paper palette and input handling."""
from functools import lru_cache
from math import ceil
from pathlib import Path
import AppKit as A
import objc
import Quartz.CoreGraphics
from .note_and_task_model import PAPERS, Sheet
from .window_geometry import Frame, fit, resized, grow_frame

INK = "3F3A38"
PAPER = "F5F2ED"
SAGE = "68785B"
ZH = {
    "Easy resizing": "轻松调整大小",
    "Wider drag targets along edges and corners.": "扩大边缘和角落的拖动范围。",
    "Settings": "设置", "Sticky Note": "便签", "Calendar": "日历",
    "New Sticky Note": "新建便签", "Show Calendar": "显示日历",
    "Quit J Notes": "退出 J Notes", "Reset Tray Position": "重置工具栏位置",
    "Delete": "删除", "Cancel": "取消", "Lock Position": "锁定位置",
    "Unlock Position": "解锁位置", "Paper Color": "纸张颜色",
    "Oat": "燕麦", "Sage": "鼠尾草绿", "Mist Blue": "雾蓝", "Dusty Mauve": "灰紫",
    "Taupe": "灰褐", "Clay": "陶土", 
    "Mark Complete": "标记为完成", "Mark Incomplete": "标记为未完成",
      "Expand Tray": "展开工具栏",
    "Collapse Tray": "折叠工具栏", "Launch at login": "登录时启动",
    "Language": "语言", "Font size": "字号", "Open Data Folder": "打开数据文件夹",
    "This cannot be undone.": "此操作无法撤销。", "Delete note": "删除便签",
    "Move Tray": "移动工具栏", "Smaller Text": "缩小字号", "Larger Text": "放大字号",
    "Use the desktop tray to create a sticky or open your task calendar.": "使用桌面工具栏新建便签或打开任务日历。",
    "Restore the desktop quietly when you sign in.": "登录后自动恢复桌面，不打开设置。",
    "Applies to notes and calendar tasks.": "适用于便签和日历任务。",
    "Allow J Notes in System Settings → General → Login Items.": "请在系统设置 → 通用 → 登录项中允许 J Notes。",
    "Could not save": "无法保存", "Try Again": "重试", "Keep Editing": "继续编辑",
    "Drag to create": "拖动以新建", "Desktop tray": "桌面工具栏",
    "Note text": "便签内容", "Task": "事项", "Could not update login item": "无法更新登录项",
}


def color(value, alpha=1):
    """Convert a six-digit sRGB hex string and opacity to an AppKit color."""
    return A.NSColor.colorWithSRGBRed_green_blue_alpha_(
        *(int(value[i:i+2], 16)/255 for i in (0, 2, 4)), alpha)


def rect(x, y, w, h):
    """Build an AppKit rectangle from coordinates and dimensions in points."""
    return A.NSMakeRect(x, y, w, h)


def screens():
    """Return visible display frames excluding the Dock and menu bar."""
    return [(*s.visibleFrame().origin, *s.visibleFrame().size) for s in A.NSScreen.screens()]


def place(parent, view, bounds):
    """Position and attach a child view, returning it for additional configuration."""
    view.setFrame_(rect(*bounds))
    parent.addSubview_(view)
    return view


class Canvas(A.NSView):
    """Lay out controls from the top left instead of AppKit’s default bottom left."""
    def isFlipped(self):
        """Make vertical view coordinates increase downward."""
        return True


def panel(parent, bounds, fill, radius=0, cls=Canvas):
    """Create a layer-backed surface with clipped rounded corners and optional parent."""
    v = cls.alloc().initWithFrame_(rect(*bounds))
    v.setWantsLayer_(True)
    v.layer().setBackgroundColor_(fill.CGColor())
    v.layer().setCornerRadius_(radius)
    v.layer().setMasksToBounds_(True)
    if parent is not None:
        parent.addSubview_(v)
    return v


def label(parent, text, bounds, size=13, weight=0, tint=INK, center=False):
    """Create a non-editable text label using the system font."""
    v = A.NSTextField.labelWithString_(text)
    v.setFont_(A.NSFont.systemFontOfSize_weight_(size, weight))
    v.setTextColor_(color(tint))
    if center:
        v.setAlignment_(A.NSTextAlignmentCenter)
    return place(parent, v, bounds)


@lru_cache(maxsize=None)
def icon_image(name: str):
    """Load each custom picture once. The @2x files have two pixels per Mac point."""
    path = Path(__file__).parent.parent / "icons" / f"{name}@2x.png"
    image = A.NSImage.alloc().initWithContentsOfFile_(str(path))
    if image is None:
        raise FileNotFoundError(path)
    return image


def paper_swatch(name: str, dropdown=False):
    """The menu shows a plain circle. The toolbar also needs a small arrow."""
    color_name = name.lower().replace(" ", "_")
    if dropdown:
        return icon_image("dropdown_" + color_name)
    return icon_image("swatch_" + color_name)


def symbol(name, title, size):
    """Configure an SF Symbol with a localized description and consistent point size."""
    img = A.NSImage.imageWithSystemSymbolName_accessibilityDescription_(name, title)
    cfg = A.NSImageSymbolConfiguration.configurationWithPointSize_weight_(size, A.NSFontWeightRegular)
    return img.imageWithSymbolConfiguration_(cfg)


class ActionButton(A.NSButton):
    """Bridge an AppKit target-action message to a Python callback."""
    def invoke_(self, sender):
        """Execute the button action for a click or accessibility activation."""
        self.callback()

    def acceptsFirstMouse_(self, event):
        """Allow interaction on the first click even when another app is active."""
        return True


def button(parent, bounds, title, callback, icon=None, size=15, tint=INK):
    """Create a borderless button with an accessible title and optional SF Symbol."""
    b = ActionButton.alloc().initWithFrame_(rect(*bounds))
    b.callback = callback
    b.setTarget_(b)
    b.setAction_("invoke:")
    b.setBordered_(False)
    b.setButtonType_(A.NSButtonTypeMomentaryChange)
    b.setTitle_("" if icon else title)
    b.setToolTip_(title)
    b.setAccessibilityLabel_(title)
    if icon:
        b.setImage_(symbol(icon, title, size))
        b.setImagePosition_(A.NSImageOnly)
    b.setContentTintColor_(color(tint))
    parent.addSubview_(b)
    return b


class Desktop(A.NSPanel):
    """A desktop panel that can accept keyboard input without becoming a normal app window."""
    def canBecomeKeyWindow(self):
        """Allow the text editor to receive keystrokes in a borderless panel."""
        return True


def desktop(bounds, fill, radius=12):
    """Create a rounded panel above desktop icons and below ordinary app windows."""
    w = Desktop.alloc().initWithContentRect_styleMask_backing_defer_(
        rect(*bounds), A.NSWindowStyleMaskBorderless | A.NSWindowStyleMaskNonactivatingPanel,
        A.NSBackingStoreBuffered, False)
    w.setReleasedWhenClosed_(False)
    w.setFloatingPanel_(False)
    w.setHidesOnDeactivate_(False)
    w.setBecomesKeyOnlyIfNeeded_(True)
    w.setOpaque_(False)
    w.setHasShadow_(True)
    w.setBackgroundColor_(A.NSColor.clearColor())
    w.setLevel_(A.NSNormalWindowLevel-1)
    w.setCollectionBehavior_(A.NSWindowCollectionBehaviorStationary |
                             A.NSWindowCollectionBehaviorIgnoresCycle)
    w.setAppearance_(A.NSAppearance.appearanceNamed_(A.NSAppearanceNameAqua))
    surface = panel(None, (0, 0, *bounds[2:]), fill, radius)
    w.setContentView_(surface)
    surface.layer().setCornerCurve_("continuous")
    return w


class Handle(Canvas):
    """Track header or tray grip drags and save the resulting screen position."""
    def acceptsFirstMouse_(self, event):
        """Allow interaction on the first click even when another app is active."""
        return True

    def hitTest_(self, point):
        """Route clicks on decorative children to the drag handle."""
        return self if objc.super(Handle, self).hitTest_(point) is not None else None

    def mouseDown_(self, event):
        """Remember the initial pointer and panel origins for a drag."""
        self.window().orderFrontRegardless()
        self.start = A.NSEvent.mouseLocation()
        self.origin = self.window().frame().origin

    def mouseDragged_(self, event):
        """Move the window by the pointer delta unless its position is locked."""
        if not self.model.get("locked"):
            p = A.NSEvent.mouseLocation()
            self.window().setFrameOrigin_((self.origin.x+p.x-self.start.x,
                                           self.origin.y+p.y-self.start.y))

    def mouseUp_(self, event):
        """Keep the released window visible and persist its final position."""
        frame = self.window().frame()
        pos = fit(*frame.origin, *frame.size, screens())
        self.window().setFrameOrigin_(pos)
        self.model["x"], self.model["y"] = pos
        self.owner.save()


class PaperTool(ActionButton):
    """A tray tool that creates a sheet by click, drag or keyboard activation."""
    def mouseDown_(self, event):
        """Start a potential drag and highlight the selected tool."""
        self.start = A.NSEvent.mouseLocation()
        self.preview = None
        self.highlight_(True)

    def mouseDragged_(self, event):
        """Show and move a transparent preview after the pointer exceeds the drag threshold."""
        p = A.NSEvent.mouseLocation()
        if self.preview is None:
            if abs(p.x-self.start.x)+abs(p.y-self.start.y) < 4:
                return
            width, height = (260, 260) if self.kind == "sticky" else self.owner.calendar_size()
            paper = "Oat" if self.kind == "sticky" else self.owner.state["calendar"]["paper"]
            self.preview = desktop((0, 0, width, height), color(PAPERS[paper]))
            self.preview.setAlphaValue_(.78)
            self.preview.setIgnoresMouseEvents_(True)
            self.preview.setLevel_(A.NSFloatingWindowLevel)
            label(self.preview.contentView(), self.toolTip(), (0, 6, width, 22), 14, center=True)
        self.preview.setFrameTopLeftPoint_((p.x-self.preview.frame().size.width/2, p.y+16))
        self.preview.orderFrontRegardless()

    def mouseUp_(self, event):
        """Convert the preview to a sheet or use automatic placement for a click."""
        self.highlight_(False)
        if self.preview is not None:
            self.mouseDragged_(event)
            origin = self.preview.frame().origin
            self.preview.close()
            self.preview = None
            self.owner.open_tool(self.kind, tuple(origin))
        else:
            self.owner.open_tool(self.kind)

    def invoke_(self, sender):
        """Create a new sheet at an available position for keyboard or accessibility activation."""
        self.owner.open_tool(self.kind)


class Fold(A.NSImageView):
    """Let clicks on the folded corner reach the resize handle underneath."""

    def hitTest_(self, point):
        """Ignore pointer events on this decoration."""
        return None


def fold(view, width, height, size):
    """Reuse one image for the small tray corner and the larger sticky corner."""
    corner = Fold.alloc().init()
    corner.setImage_(icon_image("paper_fold"))
    corner.setImageScaling_(A.NSImageScaleProportionallyUpOrDown)
    return place(view, corner, (width-size, height-size, size, size))


def tray(owner):
    """Build the movable desktop tray in expanded or compact mode."""
    t = owner.tr
    m = owner.state["tray"]
    small = m["collapsed"]
    width = 68 if small else 236
    x, y = fit(m["x"], m["y"], width, 64, screens())
    w = desktop((x, y, width, 64), color(PAPER), 20)
    w.setTitle_(t("Desktop tray"))
    v = w.contentView()
    grip = panel(v, (0, 0, 32, 64), color(PAPER), cls=Handle)
    grip.owner, grip.model = owner, m
    grip.setToolTip_(t("Move Tray"))
    for dx in (13, 19):
        for dy in (24, 31, 38):
            panel(grip, (dx, dy, 3, 3), color("8A817A"), 1.5)
    if not small:
        for i, (kind, icon, title, paper) in enumerate([
                ("sticky", "note.text", "Sticky Note", "Oat"),
                ("calendar", "calendar", "Calendar", "Sage")]):
            box = panel(v, (40+i*54, 13, 38, 38), color(PAPERS[paper]), 7)
            box.layer().setBorderWidth_(.5)
            box.layer().setBorderColor_(color(INK, .13).CGColor())
            fold(box, 38, 38, 12)
            b = PaperTool.alloc().initWithFrame_(box.bounds())
            b.kind, b.owner = kind, owner
            b.setTarget_(b)
            b.setAction_("invoke:")
            b.setTitle_("")
            b.setImage_(symbol(icon, t(title), 16))
            b.setImagePosition_(A.NSImageOnly)
            b.setBordered_(False)
            b.setContentTintColor_(color(INK, .85))
            b.setToolTip_(t(title))
            b.setAccessibilityLabel_(t(title))
            box.addSubview_(b)
        panel(v, (150, 16, 1, 32), color(INK, .14))
        button(v, (160, 13, 34, 38), t("Settings"), owner.settings, "gearshape", 19)
    button(v, (29, 13, 34, 38) if small else (195, 13, 34, 38),
           t("Expand Tray" if small else "Collapse Tray"), owner.collapse,
           "chevron.right" if small else "chevron.left", 13)
    w.orderFrontRegardless()
    return w


def scroll(parent, bounds):
    """Create a transparent scrolling region with an automatically hidden scrollbar."""
    s = A.NSScrollView.alloc().initWithFrame_(rect(*bounds))
    s.setDrawsBackground_(False)
    s.setHasVerticalScroller_(True)
    s.setAutohidesScrollers_(True)
    s.setScrollerStyle_(A.NSScrollerStyleOverlay)
    parent.addSubview_(s)
    return s


@lru_cache(maxsize=8)
def resize_cursor(side):
    """Select the Mac's two-way resize arrows for an edge or a corner."""
    if hasattr(A.NSCursor, "frameResizeCursorFromPosition_inDirections_"):
        # AppKit assigns one bit per side. Combining two sides selects a corner.
        positions = {"t": 1, "l": 2, "b": 4, "r": 8}
        position = sum(positions[letter] for letter in side)
        return A.NSCursor.frameResizeCursorFromPosition_inDirections_(position, 3)

    # Earlier macOS versions offer only horizontal and vertical resize cursors.
    if len(side) == 2:
        name = "arrow.up.left.and.arrow.down.right" if side in ("lt", "rb") else "arrow.up.right.and.arrow.down.left"
        image = symbol(name, "Resize", 17)
        if image:
            size = image.size()
            return A.NSCursor.alloc().initWithImage_hotSpot_(image, (size.width/2, size.height/2))
    if side in ("l", "r"):
        return A.NSCursor.resizeLeftRightCursor()
    return A.NSCursor.resizeUpDownCursor()


def install_resize_edges(card):
    """Add the same eight invisible handles above the content of either window."""
    card.w.setAcceptsMouseMovedEvents_(True)
    card.edges = {}
    for side in ("l", "r", "t", "b", "lt", "rt", "lb", "rb"):
        edge = ResizeEdge.alloc().initWithFrame_(rect(0, 0, 1, 1))
        edge.card, edge.side = card, side
        edge.pointer = resize_cursor(side)
        edge.dragging = False
        card.w.contentView().addSubview_(edge)
        card.edges[side] = edge

        # Desktop panels often have no keyboard focus. Track hover even then.
        # AppKit only accepts cursorUpdate in an active app, so use two areas.
        hover = A.NSTrackingActiveAlways | A.NSTrackingMouseEnteredAndExited | A.NSTrackingMouseMoved
        cursor = A.NSTrackingActiveInActiveApp | A.NSTrackingCursorUpdate
        for mode in (hover, cursor):
            area = A.NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
                A.NSZeroRect, mode | A.NSTrackingInVisibleRect, edge, None)
            edge.addTrackingArea_(area)


def layout_resize_edges(card):
    """Keep hover and click targets identical, leaving room for toolbar buttons."""
    _, _, width, height = card.frame()
    if card.owner.state.get("easy_resize", True):
        side, top, bottom, corner = 11, 9, 12, 24
    else:
        side, top, bottom, corner = 6, 5, 6, 14

    # The top corners stay shallow so they don't cover Lock and Delete.
    frames = {
        "lt": (0, 0, corner, top),
        "t": (corner, 0, width-2*corner, top),
        "rt": (width-corner, 0, corner, top),
        "l": (0, top, side, height-top-corner),
        "r": (width-side, top, side, height-top-corner),
        "lb": (0, height-corner, corner, corner),
        "b": (corner, height-bottom, width-2*corner, bottom),
        "rb": (width-corner, height-corner, corner, corner),
    }
    for name, frame in frames.items():
        card.edges[name].setFrame_(rect(*frame))


class ResizeEdge(Canvas):
    """Keep the resize arrow visible from first hover through release."""
    def acceptsFirstMouse_(self, event):
        """Allow the first click to start a drag even in an inactive panel."""
        return True

    def cursorUpdate_(self, event):
        """Respond to AppKit's request for the current pointer."""
        self.pointer.set()

    def mouseEntered_(self, event):
        """Show the resize arrow before the user clicks."""
        self.pointer.set()

    def mouseMoved_(self, event):
        """Reassert the arrow if a nearby text field changed it."""
        self.pointer.set()

    def mouseExited_(self, event):
        """Leave other views free to choose their own cursor after hover."""
        if not self.dragging and A.NSCursor.currentCursor() == self.pointer:
            A.NSCursor.arrowCursor().set()

    def mouseDown_(self, event):
        """Snapshot the original frame and screen bounds at the start of resizing."""
        self.window().orderFrontRegardless()
        self.start = A.NSEvent.mouseLocation()
        self.dragging = True
        self.pointer.set()
        self.original = self.card.frame()
        self.bounds_at_start = self.card.screen()

    def mouseDragged_(self, event):
        """Convert the current pointer movement to a constrained sheet frame."""
        point = A.NSEvent.mouseLocation()
        frame = resized(self.original, self.side, round(point.x-self.start.x),
                        round(point.y-self.start.y), self.bounds_at_start,
                        getattr(self.card,"minimum_size",(234,140)))
        self.card.resize(frame)
        self.pointer.set()

    def mouseUp_(self, event):
        """Persist dimensions after the user releases the resize handle."""
        self.dragging = False
        point = self.convertPoint_fromView_(self.window().mouseLocationOutsideOfEventStream(), None)
        if A.NSPointInRect(point, self.bounds()):
            self.pointer.set()
        else:
            self.mouseExited_(event)
        self.card.owner.save()


class Card(A.NSObject):
    """Manage one editable sticky, its toolbar and its resize handles."""
    note: Sheet
    """Shared model for this panel and its text editor."""

    @objc.python_method
    def show(self, owner, note: Sheet) -> None:
        """Construct the sheet from saved data and fit it to a connected screen."""
        self.owner, self.note = owner, note
        self.tr = owner.tr
        self.size = note.get("font", owner.state["font"])
        width = note.get("width", 260)
        height = note.get("height", 260)
        displays = screens()
        x, y = fit(note["x"], note["y"], width, height, displays)
        screen = next(s for s in displays if s[0] <= x < s[0]+s[2] and s[1] <= y < s[1]+s[3])
        width, height = min(width, screen[2]), min(height, screen[3])
        paper = PAPERS[note["paper"]]
        self.w = desktop((x, y, width, height), color(paper))
        self.w.setTitle_(self.tr("Sticky Note")+" "+str(note["number"]))
        v = self.w.contentView()
        self.body = panel(v, (0, 0, width, height), color("FFF7EF", .52))
        self.header = panel(v, (0, 0, width, 36), color(paper), cls=Handle)
        self.header.owner, self.header.model = owner, note
        self.number = label(self.header, str(note["number"]), (0, 6, 50, 21), 16,
                            A.NSFontWeightLight, center=True)
        self.font_group = panel(self.header, (0, 5, 70, 22), color("FFFFFF", .32), 9)
        self.font_value = label(self.font_group, str(self.size), (22, 3, 26, 17), 12, center=True)
        self.font_value.setFont_(A.NSFont.monospacedDigitSystemFontOfSize_weight_(12, A.NSFontWeightMedium))
        self.font_value.setAccessibilityLabel_(self.tr("Font size"))
        self.controls = []
        for title, callback, icon in [
            ("Unlock Position" if note["locked"] else "Lock Position", self.lock,
             "lock.fill" if note["locked"] else "lock.open"),
            ("Paper Color", self.choose_color, None),
            ("Smaller Text", lambda: self.font(-1), "minus"),
            ("Larger Text", lambda: self.font(1), "plus"),
            ("Delete", lambda: owner.delete(note), "trash"),
        ]:
            b = button(v, (0, 0, 24 if icon else 38, 30), self.tr(title), callback, icon, 14)
            if not icon:
                b.setTitle_("")
                b.setImagePosition_(A.NSImageOnly)
                b.setImage_(paper_swatch(note["paper"], True))
            self.controls.append(b)
        self.controls[2].setEnabled_(self.size > 12)
        self.controls[3].setEnabled_(self.size < 24)
        self.editor(width, height)
        self.fold = fold(v, width, height, 36)
        install_resize_edges(self)
        self.layout()
        self.w.orderFrontRegardless()

    @objc.python_method
    def frame(self) -> Frame:
        """Return the current bottom-left origin and panel dimensions in points."""
        f = self.w.frame()
        return (*f.origin, *f.size)

    @objc.python_method
    def screen(self) -> Frame:
        """Get the usable display frame for this panel."""
        s = (self.w.screen() or A.NSScreen.mainScreen()).visibleFrame()
        return (*s.origin, *s.size)

    @objc.python_method
    def resize(self, frame: Frame) -> None:
        """Update the window, model and child layout together when its frame changes."""
        if frame == self.frame():
            return
        x, y, width, height = frame
        self.w.setFrame_display_(rect(*frame), False)
        self.note.update(x=x, y=y, width=width, height=height)
        self.layout()
        self.w.invalidateShadow()
        self.w.displayIfNeeded()

    @objc.python_method
    def layout(self):
        """Place the header, paper, editing area and eight resize targets at the current size."""
        _, _, w, h = self.frame()
        self.body.setFrame_(rect(0, 0, w, h))
        self.header.setFrame_(rect(0, 0, w, 36))
        self.number.setFrameOrigin_((w/2-25, 6))
        self.font_group.setFrameOrigin_((w-105, 5))
        for b, x in zip(self.controls, (7, 34, w-105, w-59, w-30)):
            b.setFrameOrigin_((x, 1))
        self.scroller.setFrame_(rect(11, 44, w-22, h-66))
        self.fold.setFrameOrigin_((w-36, h-36))
        self.text.setMinSize_((0, h-66))
        self.text.setFrameSize_((w-22, max(h-66, self.text.frame().size.height)))
        self.text.sizeToFit()
        layout_resize_edges(self)

    @objc.python_method
    def grow(self):
        """Measure the current content and enlarge its sheet up to the available screen height."""
        manager = self.text.layoutManager()
        container = self.text.textContainer()
        manager.ensureLayoutForTextContainer_(container)
        needed = ceil(max(A.NSMaxY(manager.usedRectForTextContainer_(container)),
                          A.NSMaxY(manager.extraLineFragmentRect()))) + 74
        if needed > self.frame()[3]:
            self.resize(grow_frame(self.frame(), needed, self.screen()))

    @objc.python_method
    def editor(self, width, height):
        """Set up a wrapping, undoable plain-text editor for a sticky."""
        self.scroller = scroll(self.w.contentView(), (11, 44, width-22, height-66))
        e = A.NSTextView.alloc().initWithFrame_(rect(0, 0, width-22, height-66))
        e.setRichText_(False)
        e.setImportsGraphics_(False)
        e.setDrawsBackground_(False)
        e.setAllowsUndo_(True)
        e.setTextContainerInset_((3, 3))
        e.setVerticallyResizable_(True)
        e.setHorizontallyResizable_(False)
        e.setAutoresizingMask_(A.NSViewWidthSizable)
        e.textContainer().setWidthTracksTextView_(True)
        e.setString_(self.note["text"])
        e.setFont_(A.NSFont.systemFontOfSize_(self.size))
        e.setTextColor_(color(INK))
        e.setInsertionPointColor_(color(INK))
        e.setAccessibilityLabel_(self.tr("Note text"))
        e.setDelegate_(self)
        self.scroller.setDocumentView_(e)
        self.text = e

    def textDidChange_(self, notification):
        """Save committed sticky text after input-method composition and grow the panel as needed."""
        # A Chinese input method may still be offering candidate characters.
        if self.text.hasMarkedText():
            return

        # This dictionary is also in the notebook, so the next save sees the edit.
        self.note["text"] = str(self.text.string())
        self.grow()
        self.owner.schedule()

    @objc.python_method
    def lock(self):
        """Toggle whether the numbered header can move its sheet."""
        self.note["locked"] = not self.note["locked"]
        self.owner.redraw(self.note)

    @objc.python_method
    def color_menu(self):
        """Build the localized paper menu with a checkmark on the current color."""
        return paper_menu(self, self.note["paper"])

    @objc.python_method
    def choose_color(self):
        """Open the color selector below the circular swatch."""
        self.color_menu().popUpMenuPositioningItem_atLocation_inView_(
            None, (34, 35), self.header)

    def pickPaper_(self, sender):
        """Apply the selected paper name to the model, header and swatch."""
        name = str(sender.representedObject())
        self.note["paper"] = name
        fill = color(PAPERS[name]).CGColor()
        for view in (self.w.contentView(), self.header):
            view.layer().setBackgroundColor_(fill)
        self.controls[1].setImage_(paper_swatch(name, True))
        self.owner.save()

    @objc.python_method
    def font(self, delta):
        """Adjust one sheet’s font within 12–24 points and update the numeric readout."""
        self.w.makeFirstResponder_(None)
        self.size = max(12, min(24, self.size+delta))
        self.note["font"] = self.size
        self.font_value.setStringValue_(str(self.size))
        self.controls[2].setEnabled_(self.size > 12)
        self.controls[3].setEnabled_(self.size < 24)
        self.text.setFont_(A.NSFont.systemFontOfSize_(self.size))
        self.grow()
        self.owner.save()


def paper_menu(owner, selected):
    """Build the shared calendar and sticky paper palette."""
    menu = A.NSMenu.alloc().initWithTitle_(owner.tr("Paper Color"))
    for name in PAPERS:
        item = menu.addItemWithTitle_action_keyEquivalent_(owner.tr(name), "pickPaper:", "")
        item.setTarget_(owner)
        item.setRepresentedObject_(name)
        item.setImage_(paper_swatch(name))
        item.setState_(int(name == selected))
    return menu
