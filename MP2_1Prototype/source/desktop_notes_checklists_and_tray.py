"""Native AppKit views, paper palette and input handling."""
from math import ceil
import AppKit as A
import objc
import Quartz.CoreGraphics
from notebook_storage_and_layout import PAPERS, fit, resized, grow_frame, display_order

INK = "3F3A38"
PAPER = "F5F2ED"
SAGE = "68785B"
ZH = {
    "Settings": "设置", "Sticky Note": "便签", "To-Do List": "待办清单",
    "New Sticky Note": "新建便签", "New To-Do List": "新建待办清单",
    "Quit J Notes": "退出 J Notes", "Reset Tray Position": "重置工具栏位置",
    "Delete": "删除", "Cancel": "取消", "Lock Position": "锁定位置",
    "Unlock Position": "解锁位置", "Paper Color": "纸张颜色",
    "Oat": "燕麦", "Sage": "鼠尾草绿", "Mist Blue": "雾蓝", "Dusty Mauve": "灰紫",
    "Taupe": "灰褐", "Clay": "陶土", "Delete Item": "删除事项",
    "Mark Complete": "标记为完成", "Mark Incomplete": "标记为未完成",
    "Add Item": "添加事项", "New item": "新事项", "Expand Tray": "展开工具栏",
    "Collapse Tray": "折叠工具栏", "Launch at login": "登录时启动",
    "Language": "语言", "Font size": "字号", "Open Data Folder": "打开数据文件夹",
    "This cannot be undone.": "此操作无法撤销。", "Delete note": "删除便签",
    "Delete list": "删除清单", "Move Tray": "移动工具栏", "Smaller Text": "缩小字号", "Larger Text": "放大字号",
    "Drag either icon from the desktop tray or click it to create a note or list.": "从桌面工具栏拖出图标，或点按图标来新建便签或清单。",
    "Restore the desktop quietly when you sign in.": "登录后自动恢复桌面，不打开设置。",
    "Applies to all notes and lists.": "适用于所有便签和清单。",
    "Allow J Notes in System Settings → General → Login Items.": "请在系统设置 → 通用 → 登录项中允许 J Notes。",
    "Could not save": "无法保存", "Try Again": "重试", "Keep Editing": "继续编辑",
    "Drag to create": "拖动以新建", "Desktop tray": "桌面工具栏",
    "Note text": "便签内容", "Task": "事项", "Could not update login item": "无法更新登录项",
}


def color(value, alpha=1):
    return A.NSColor.colorWithSRGBRed_green_blue_alpha_(
        *(int(value[i:i+2], 16)/255 for i in (0, 2, 4)), alpha)


def rect(x, y, w, h):
    return A.NSMakeRect(x, y, w, h)


def screens():
    return [(*s.visibleFrame().origin, *s.visibleFrame().size) for s in A.NSScreen.screens()]


def place(parent, view, bounds):
    view.setFrame_(rect(*bounds))
    parent.addSubview_(view)
    return view


class Canvas(A.NSView):
    def isFlipped(self):
        return True


def panel(parent, bounds, fill, radius=0, cls=Canvas):
    v = cls.alloc().initWithFrame_(rect(*bounds))
    v.setWantsLayer_(True)
    v.layer().setBackgroundColor_(fill.CGColor())
    v.layer().setCornerRadius_(radius)
    v.layer().setMasksToBounds_(True)
    if parent is not None:
        parent.addSubview_(v)
    return v


def label(parent, text, bounds, size=13, weight=0, tint=INK, center=False):
    v = A.NSTextField.labelWithString_(text)
    v.setFont_(A.NSFont.systemFontOfSize_weight_(size, weight))
    v.setTextColor_(color(tint))
    if center:
        v.setAlignment_(A.NSTextAlignmentCenter)
    return place(parent, v, bounds)


def paper_swatch(name, dropdown=False):
    image = A.NSImage.alloc().initWithSize_((29 if dropdown else 16, 16))
    image.lockFocus()
    try:
        circle = A.NSBezierPath.bezierPathWithOvalInRect_(rect(1, 1, 14, 14))
        color(PAPERS[name]).setFill()
        circle.fill()
        color(INK, .85 if dropdown else .35).setStroke()
        circle.setLineWidth_(1.2 if dropdown else .7)
        circle.stroke()
        if dropdown:
            inner = A.NSBezierPath.bezierPathWithOvalInRect_(rect(2.25, 2.25, 11.5, 11.5))
            color("FFFFFF", .9).setStroke()
            inner.setLineWidth_(1.35)
            inner.stroke()
            color(INK).setStroke()
            path = A.NSBezierPath.bezierPath()
            path.moveToPoint_((20, 9.5))
            path.lineToPoint_((23.5, 6))
            path.lineToPoint_((27, 9.5))
            path.setLineWidth_(1.4)
            path.stroke()
    finally:
        image.unlockFocus()
    return image


def symbol(name, title, size):
    img = A.NSImage.imageWithSystemSymbolName_accessibilityDescription_(name, title)
    cfg = A.NSImageSymbolConfiguration.configurationWithPointSize_weight_(size, A.NSFontWeightRegular)
    return img.imageWithSymbolConfiguration_(cfg)


class ActionButton(A.NSButton):
    def invoke_(self, sender):
        self.callback()

    def acceptsFirstMouse_(self, event):
        return True


def button(parent, bounds, title, callback, icon=None, size=15, tint=INK):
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
    def canBecomeKeyWindow(self):
        return True


def desktop(bounds, fill, radius=12):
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
    def acceptsFirstMouse_(self, event):
        return True

    def hitTest_(self, point):
        return self if objc.super(Handle, self).hitTest_(point) is not None else None

    def mouseDown_(self, event):
        self.window().orderFrontRegardless()
        self.start = A.NSEvent.mouseLocation()
        self.origin = self.window().frame().origin

    def mouseDragged_(self, event):
        if not self.model.get("locked"):
            p = A.NSEvent.mouseLocation()
            self.window().setFrameOrigin_((self.origin.x+p.x-self.start.x,
                                           self.origin.y+p.y-self.start.y))

    def mouseUp_(self, event):
        frame = self.window().frame()
        pos = fit(*frame.origin, *frame.size, screens())
        self.window().setFrameOrigin_(pos)
        self.model["x"], self.model["y"] = pos
        self.owner.save()


class PaperTool(ActionButton):
    def mouseDown_(self, event):
        self.start = A.NSEvent.mouseLocation()
        self.preview = None
        self.highlight_(True)

    def mouseDragged_(self, event):
        p = A.NSEvent.mouseLocation()
        if self.preview is None:
            if abs(p.x-self.start.x)+abs(p.y-self.start.y) < 4:
                return
            height = 260 if self.kind == "sticky" else 380
            paper = "Oat" if self.kind == "sticky" else "Sage"
            self.preview = desktop((0, 0, 260, height), color(PAPERS[paper]))
            self.preview.setAlphaValue_(.78)
            self.preview.setIgnoresMouseEvents_(True)
            self.preview.setLevel_(A.NSFloatingWindowLevel)
            label(self.preview.contentView(), self.toolTip(), (0, 6, 260, 22), 14, center=True)
        self.preview.setFrameTopLeftPoint_((p.x-130, p.y+16))
        self.preview.orderFrontRegardless()

    def mouseUp_(self, event):
        self.highlight_(False)
        if self.preview is not None:
            self.mouseDragged_(event)
            origin = self.preview.frame().origin
            self.preview.close()
            self.preview = None
            self.owner.new(self.kind, tuple(origin))
        else:
            self.owner.new(self.kind)

    def invoke_(self, sender):
        self.owner.new(self.kind)


class Fold(Canvas):
    def hitTest_(self, p):
        return None

    def drawRect_(self, dirty):
        d = self.bounds().size.width
        def triangle(points, hexcode, opacity):
            path = A.NSBezierPath.bezierPath()
            path.moveToPoint_(points[0])
            for pt in points[1:]:
                path.lineToPoint_(pt)
            path.closePath()
            color(hexcode, opacity).setFill()
            path.fill()
        triangle([(0,d), (d,0), (d,d)], "B8A38D", .35)
        triangle([(0,d), (d,0), (d,d*.16), (d*.16,d)], "8C7A6E", .25)
        triangle([(0,d), (d,0), (.19*d,.28*d)], "FFFBF4", .95)
        triangle([(0,d), (.19*d,.28*d), (.27*d,.32*d)], "DED3C3", .85)


def fold(view, w, h, d):
    return place(view, Fold.alloc().init(), (w-d, h-d, d, d))


def tray(owner):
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
                ("list", "checklist", "To-Do List", "Sage")]):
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
    s = A.NSScrollView.alloc().initWithFrame_(rect(*bounds))
    s.setDrawsBackground_(False)
    s.setHasVerticalScroller_(True)
    s.setAutohidesScrollers_(True)
    s.setScrollerStyle_(A.NSScrollerStyleOverlay)
    parent.addSubview_(s)
    return s


class TaskField(A.NSTextField):
    def advance_(self, sender):
        self.card.add()


class ResizeEdge(Canvas):
    """A narrow hit target inside a transparent, borderless panel."""
    def acceptsFirstMouse_(self, event):
        return True

    def resetCursorRects(self):
        cursor = A.NSCursor.resizeLeftRightCursor() if self.side in ("l", "r") else A.NSCursor.resizeUpDownCursor()
        if len(self.side) == 2:
            cursor = A.NSCursor.crosshairCursor()
        self.addCursorRect_cursor_(self.bounds(), cursor)

    def mouseDown_(self, event):
        self.window().orderFrontRegardless()
        self.start = A.NSEvent.mouseLocation()
        self.original = self.card.frame()
        self.bounds_at_start = self.card.screen()

    def mouseDragged_(self, event):
        point = A.NSEvent.mouseLocation()
        frame = resized(self.original, self.side, round(point.x-self.start.x),
                        round(point.y-self.start.y), self.bounds_at_start)
        self.card.resize(frame)

    def mouseUp_(self, event):
        self.card.owner.save()


class Card(A.NSObject):
    @objc.python_method
    def show(self, owner, note):
        self.owner, self.note = owner, note
        self.tr = owner.tr
        self.size = note.get("font", owner.state["font"])
        self.sticky = note["kind"] == "sticky"
        width = note.get("width", 260)
        height = note.get("height", 260 if self.sticky else 380)
        displays = screens()
        x, y = fit(note["x"], note["y"], width, height, displays)
        screen = next(s for s in displays if s[0] <= x < s[0]+s[2] and s[1] <= y < s[1]+s[3])
        width, height = min(width, screen[2]), min(height, screen[3])
        paper = PAPERS[note["paper"]]
        self.w = desktop((x, y, width, height), color(paper))
        self.w.setTitle_(self.tr("Sticky Note" if self.sticky else "To-Do List")+" "+str(note["number"]))
        v = self.w.contentView()
        self.body = panel(v, (0, 0, width, height), color("FFF7EF" if self.sticky else PAPER,
                                                            .52 if self.sticky else .73))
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
        if self.sticky:
            self.editor(width, height)
            self.fold = fold(v, width, height, 36)
        else:
            self.rings = []
            for _ in range(2):
                ring = panel(v, (0, 0, 10, 14), A.NSColor.clearColor())
                panel(ring, (0, 4, 10, 10), color(INK, .65), 5)
                panel(ring, (2, -3, 6, 14), color("8A817A"), 3)
                panel(ring, (3, -3, 3, 13), color("E3DDD3"), 1.5)
                self.rings.append(ring)
            self.scroller = scroll(v, (0, 41, width, height-50))
            self.rows()
        self.edges = {}
        for side in ("l", "r", "t", "b", "lt", "rt", "lb", "rb"):
            edge = ResizeEdge.alloc().initWithFrame_(rect(0, 0, 5, 5))
            edge.card, edge.side = self, side
            v.addSubview_(edge)
            self.edges[side] = edge
        self.layout()
        self.w.orderFrontRegardless()

    @objc.python_method
    def frame(self):
        f = self.w.frame()
        return (*f.origin, *f.size)

    @objc.python_method
    def screen(self):
        s = (self.w.screen() or A.NSScreen.mainScreen()).visibleFrame()
        return (*s.origin, *s.size)

    @objc.python_method
    def resize(self, frame):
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
        _, _, w, h = self.frame()
        self.body.setFrame_(rect(0, 0, w, h))
        self.header.setFrame_(rect(0, 0, w, 36))
        self.number.setFrameOrigin_((w/2-25, 6))
        self.font_group.setFrameOrigin_((w-105, 5))
        for b, x in zip(self.controls, (7, 34, w-105, w-59, w-30)):
            b.setFrameOrigin_((x, 1))
        if self.sticky:
            self.scroller.setFrame_(rect(11, 44, w-22, h-66))
            self.fold.setFrameOrigin_((w-36, h-36))
            self.text.setMinSize_((0, h-66))
            self.text.setFrameSize_((w-22, max(h-66, self.text.frame().size.height)))
            self.text.sizeToFit()
        else:
            for ring, x in zip(self.rings, (w/2-25, w/2+15)):
                ring.setFrameOrigin_((x, 28))
            self.scroller.setFrame_(rect(0, 41, w, h-50))
            self.layout_rows()
        bounds = [(0, 14, 6, h-28), (w-6, 14, 6, h-28),
                  (14, 0, w-28, 5), (14, h-6, w-28, 6),
                  (0, 0, 14, 14), (w-14, 0, 14, 14),
                  (0, h-14, 14, 14), (w-14, h-14, 14, 14)]
        for edge, box in zip(self.edges.values(), bounds):
            edge.setFrame_(rect(*box))
        self.w.resetCursorRects()

    @objc.python_method
    def grow(self):
        if self.sticky:
            manager = self.text.layoutManager()
            container = self.text.textContainer()
            manager.ensureLayoutForTextContainer_(container)
            needed = ceil(max(A.NSMaxY(manager.usedRectForTextContainer_(container)),
                              A.NSMaxY(manager.extraLineFragmentRect()))) + 74
        else:
            needed = self.rows_height + 50
        if needed > self.frame()[3]:
            self.resize(grow_frame(self.frame(), needed, self.screen()))

    @objc.python_method
    def editor(self, width, height):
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
        if not self.text.hasMarkedText():
            self.note["text"] = str(self.text.string())
            self.grow()
            self.owner.schedule()

    def controlTextDidChange_(self, notification):
        f = notification.object()
        if f.currentEditor() is None or not f.currentEditor().hasMarkedText():
            self.note["items"][f.tag()]["text"] = str(f.stringValue())
            f.setToolTip_(f.stringValue())
            self.layout_rows()
            self.grow()
            self.owner.schedule()

    @objc.python_method
    def rows(self, focus=None):
        items = self.note["items"]
        doc = Canvas.alloc().initWithFrame_(self.scroller.bounds())
        old = self.scroller.contentView().bounds().origin
        self.scroller.setDocumentView_(doc)
        self.fields, self.row_views, self.lines = [], [], []
        for i in display_order(items):
            item = items[i]
            done = item["done"]
            mark = button(doc, (6, 0, 32, 42), self.tr("Mark Incomplete" if done else "Mark Complete"),
                          lambda i=i: self.check(i), "checkmark.circle.fill" if done else "circle",
                          17, "536446" if done else INK)
            f = TaskField.alloc().initWithFrame_(rect(40, 0, 181, self.size+9))
            f.setBordered_(False)
            f.setDrawsBackground_(False)
            f.setFocusRingType_(A.NSFocusRingTypeNone)
            f.setUsesSingleLineMode_(False)
            f.cell().setScrollable_(False)
            f.cell().setWraps_(True)
            f.setLineBreakMode_(A.NSLineBreakByWordWrapping)
            f.setFont_(A.NSFont.systemFontOfSize_(self.size))
            f.setTextColor_(color(INK))
            f.setPlaceholderString_(self.tr("New item"))
            f.setAccessibilityLabel_(self.tr("Task")+" "+str(i+1))
            f.setToolTip_(item["text"])
            f.setStringValue_(item["text"])
            if done:
                f.setAttributedStringValue_(A.NSAttributedString.alloc().initWithString_attributes_(
                    item["text"], {A.NSStrikethroughStyleAttributeName: 1,
                                   A.NSFontAttributeName: f.font(),
                                   A.NSForegroundColorAttributeName: color("54574F")}))
                f.setEditable_(False)
                f.setSelectable_(True)
            f.setTag_(i)
            f.setDelegate_(self)
            f.card = self
            f.setTarget_(f)
            f.setAction_("advance:")
            f.cell().setSendsActionOnEndEditing_(False)
            doc.addSubview_(f)
            self.fields.append(f)
            remove = button(doc, (0, 0, 30, 42), self.tr("Delete Item"),
                            lambda i=i: self.remove(i), "xmark", 11)
            self.row_views.append((mark, f, remove))
        b = button(doc, (11, 0, 228, 42), self.tr("Add Item"), self.add)
        b.setAlignment_(A.NSTextAlignmentLeft)
        b.setFont_(A.NSFont.systemFontOfSize_(self.size))
        b.setImage_(symbol("plus", self.tr("Add Item"), 16))
        b.setImagePosition_(A.NSImageLeading)
        b.setTitle_("   "+self.tr("Add Item"))
        b.setContentTintColor_(color("57674E"))
        self.add_button = b
        self.layout_rows()
        if focus is not None:
            self.grow()
            f = next(field for field in self.fields if field.tag() == focus)
            doc.scrollRectToVisible_(f.frame())
            self.w.makeKeyAndOrderFront_(None)
            self.w.makeFirstResponder_(f)
        else:
            doc.scrollPoint_(old)

    @objc.python_method
    def layout_rows(self):
        doc = self.scroller.documentView()
        width, height = self.scroller.frame().size
        rh = max(42, self.size+22)
        y, rules = 0, []
        for mark, f, remove in self.row_views:
            text_width = width-79
            text_height = ceil(f.cell().cellSizeForBounds_(rect(0, 0, text_width, 100000)).height)
            row_height = max(rh, text_height+16)
            mark.setFrame_(rect(6, y, 32, rh))
            f.setFrame_(rect(40, y+(row_height-text_height)//2, text_width, text_height+2))
            remove.setFrame_(rect(width-38, y, 30, rh))
            y += row_height
            rules.append(y-1)
        self.add_button.setFrame_(rect(11, y, width-32, rh))
        self.rows_height = y+rh
        doc.setFrameSize_((width, max(height, self.rows_height)))
        rules.extend(range(y+rh-1, int(max(height, self.rows_height)), rh))
        while len(self.lines) > len(rules):
            self.lines.pop().removeFromSuperview()
        while len(self.lines) < len(rules):
            self.lines.append(panel(doc, (0, 0, 1, 1), color(INK, .12)))
        for line, ypos in zip(self.lines, rules):
            line.setFrame_(rect(16, ypos, width-32, 1))

    @objc.python_method
    def add(self):
        from notebook_storage_and_layout import add_item
        self.w.makeFirstResponder_(None)
        self.rows(add_item(self.note["items"]))
        self.owner.save()

    @objc.python_method
    def check(self, i):
        from notebook_storage_and_layout import toggle
        self.w.makeFirstResponder_(None)
        toggle(self.note["items"], i)
        self.rows()
        self.owner.save()

    @objc.python_method
    def remove(self, i):
        self.w.makeFirstResponder_(None)
        self.note["items"].pop(i)
        self.rows()
        self.owner.save()

    @objc.python_method
    def lock(self):
        self.note["locked"] = not self.note["locked"]
        self.owner.redraw(self.note)

    @objc.python_method
    def color_menu(self):
        menu = A.NSMenu.alloc().initWithTitle_(self.tr("Paper Color"))
        for name in PAPERS:
            item = menu.addItemWithTitle_action_keyEquivalent_(self.tr(name), "pickPaper:", "")
            item.setTarget_(self)
            item.setRepresentedObject_(name)
            item.setImage_(paper_swatch(name))
            item.setState_(int(name == self.note["paper"]))
        return menu

    @objc.python_method
    def choose_color(self):
        self.color_menu().popUpMenuPositioningItem_atLocation_inView_(
            None, (34, 35), self.header)

    def pickPaper_(self, sender):
        name = str(sender.representedObject())
        self.note["paper"] = name
        fill = color(PAPERS[name]).CGColor()
        for view in (self.w.contentView(), self.header):
            view.layer().setBackgroundColor_(fill)
        self.controls[1].setImage_(paper_swatch(name, True))
        self.owner.save()

    @objc.python_method
    def font(self, delta):
        self.w.makeFirstResponder_(None)
        self.size = max(12, min(24, self.size+delta))
        self.note["font"] = self.size
        self.font_value.setStringValue_(str(self.size))
        self.controls[2].setEnabled_(self.size > 12)
        self.controls[3].setEnabled_(self.size < 24)
        if self.sticky:
            self.text.setFont_(A.NSFont.systemFontOfSize_(self.size))
        else:
            self.rows()
        self.grow()
        self.owner.save()
