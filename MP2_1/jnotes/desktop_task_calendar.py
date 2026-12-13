"""Desktop month and week planner with native text, controls and task dragging."""
from datetime import date, timedelta
from math import ceil

import AppKit as A
import objc

from .calendar_schedule import (week_rows, week_layout, interval, move_task,
                                shift_period, forget_order)
from .calendar_task_editor import edit_task
from .desktop_sheet_and_tray_views import (Canvas, Handle, ResizeEdge, button, color,
    desktop, label, panel, rect, screens, scroll, INK, PAPER, PAPERS, paper_menu, paper_swatch)
from .window_geometry import fit, grow_frame

COLORS = {"high": ("FFE1DF", "FB394B", "9D2032"),
          "mid": ("FFF0CF", "F39200", "8C5000"),
          "low": ("D6F5EE", "00B99A", "006855")}
"""Each priority uses a pale fill, vivid indicator and high-contrast text."""
BASE = "FCFAF6"


def local_date(day, pattern):
    """Format a Gregorian calendar date with the system’s locale."""
    parser = A.NSDateFormatter.alloc().init()
    parser.setLocale_(A.NSLocale.localeWithLocaleIdentifier_("en_US_POSIX"))
    parser.setDateFormat_("yyyy-MM-dd")
    value = parser.dateFromString_(day.isoformat())
    formatter = A.NSDateFormatter.alloc().init()
    formatter.setLocalizedDateFormatFromTemplate_(pattern)
    return str(formatter.stringFromDate_(value))


def local_time(clock):
    """Display a stored 24-hour wall time using the Mac's regional settings."""
    if not clock:
        return ""
    fmt = A.NSDateFormatter.alloc().init()
    fmt.setLocale_(A.NSLocale.localeWithLocaleIdentifier_("en_US_POSIX"))
    fmt.setDateFormat_("HH:mm")
    return str(A.NSDateFormatter.localizedStringFromDate_dateStyle_timeStyle_(
        fmt.dateFromString_(clock), A.NSDateFormatterNoStyle, A.NSDateFormatterShortStyle))


class DayCell(Canvas):
    """The date and blank paper both create tasks on this day."""
    def acceptsFirstMouse_(self, event):
        """A desktop click should work while a different app is active."""
        return True

    def hitTest_(self, point):
        """Let date labels pass clicks through to the cell."""
        return self if objc.super(DayCell,self).hitTest_(point) else None

    def mouseUp_(self, event):
        """Open the editor with the clicked day already selected."""
        self.planner.edit(self.day)


class TaskStrip(Canvas):
    """One visible segment of a task with its own drag anchor."""
    def acceptsFirstMouse_(self, event):
        """Start drags on the first click."""
        return True

    def hitTest_(self, point):
        """Forward the decorative label and colored edge to this drag surface."""
        return self if objc.super(TaskStrip,self).hitTest_(point) else None

    def mouseDown_(self, event):
        """Record which day was grabbed even in the middle of a range."""
        self.origin = self.planner.pointer()
        self.source = self.planner.day_at(self.origin)
        self.dragging = False

    def mouseDragged_(self, event):
        """Highlight the destination and show the insertion point."""
        p = self.planner.pointer()
        if abs(p.x-self.origin.x)+abs(p.y-self.origin.y) > 3:
            self.dragging = True
            self.planner.doc.autoscroll_(event)
            self.planner.preview(self,self.planner.pointer())

    def mouseUp_(self, event):
        """Commit one edit, completion or drop after releasing the pointer."""
        if self.dragging:
            self.planner.drop(self,self.planner.pointer())
        elif self.convertPoint_fromView_(event.locationInWindow(),None).x < 24:
            self.planner.toggle(self.task)
        else:
            self.planner.edit(self.source,self.task)


class TaskCalendar(A.NSObject):
    """Own the single calendar window and map visible dates to saved task records."""

    @objc.python_method
    def show(self, owner, origin=None):
        """Restore the calendar to an accessible area on the current desktop."""
        self.minimum_size = (770,460)
        self.owner = owner
        self.tr = owner.tr
        self.model = owner.state["calendar"]
        self.anchor = self.today = date.today()
        self.guide = self.highlight = self.scroll = None
        self.week_start = (A.NSCalendar.currentCalendar().firstWeekday()+5)%7
        w,h = owner.calendar_size()
        x,y = origin or (self.model["x"],self.model["y"])
        x,y = fit(x,y,w,h,screens())
        self.model.update(x=x,y=y,width=w,height=h,visible=True)
        self.w = desktop((x,y,w,h),color(PAPER))
        self.w.setTitle_(self.tr("Calendar"))
        self.root = self.w.contentView()
        self.canvas = panel(self.root,(0,0,w,h),color(PAPER))
        self.edges = {}
        for side in ("l","r","t","b","lt","rt","lb","rb"):
            edge = ResizeEdge.alloc().initWithFrame_(rect(0,0,5,5))
            edge.card, edge.side = self, side
            self.root.addSubview_(edge)
            self.edges[side] = edge
        self.render()
        self.w.orderFrontRegardless()
        self.timer = A.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            30, self, "checkDate:", None, True)

    def checkDate_(self, timer):
        """Advance implicit start dates at midnight without writing a fixed date."""
        if date.today() != self.today and not A.NSApp.modalWindow():
            if self.anchor == self.today:
                self.anchor = date.today()
            self.today = date.today()
            self.render()

    @objc.python_method
    def frame(self):
        """Return the calendar geometry in global screen points."""
        f = self.w.frame()
        return (*f.origin,*f.size)

    @objc.python_method
    def screen(self):
        """Bound manual resizing by the containing display."""
        frame = (self.w.screen() or A.NSScreen.mainScreen()).visibleFrame()
        return (*frame.origin,*frame.size)

    @objc.python_method
    def resize(self, frame):
        """Resize the grid while preserving space for legible task labels."""
        x,y,w,h = frame
        if w < 770 or h < 460:
            return
        self.w.setFrame_display_(rect(*frame),False)
        self.model.update(x=x,y=y,width=w,height=h)
        self.render()
        self.w.invalidateShadow()

    @objc.python_method
    def close(self, persist=True):
        """Close the view without deleting calendar data."""
        self.timer.invalidate()
        self.w.close()
        self.w.setContentView_(None)
        self.edges = self.cells = self.strips = self.canvas = self.root = self.doc = self.scroll = None
        self.owner.planner = None
        self.model["visible"] = not persist
        if persist:
            self.owner.save()

    @objc.python_method
    def change(self, key, value):
        """Save one view preference and refresh the visible date range."""
        self.model[key] = value
        self.commit(True)

    @objc.python_method
    def commit(self, reset=False):
        """Persist calendar changes together with any pending sticky edits."""
        self.owner.save()
        self.render(reset)

    @objc.python_method
    def page(self, direction):
        """Navigate a month or week at a time."""
        self.anchor = (shift_period(self.anchor,direction) if self.model["view"]=="month"
                       else self.anchor+timedelta(days=direction*7))
        self.render(True)

    def finishEditor_(self, sender):
        """Return the selected button to the modal editor loop."""
        A.NSApp.stopModalWithCode_(sender.tag())

    @objc.python_method
    def edit(self, day, task=None):
        """Only Save commits edited fields and deletion always needs confirmation."""
        from .application_controller import alert
        result = edit_task(self,day,task)
        if result is None:
            return
        if result == "delete":
            if alert(self.tr("Delete task?"),self.tr("This cannot be undone."),
                     [self.tr("Cancel"),self.tr("Delete")]) != 1:
                return
            self.model["tasks"].remove(task)
            forget_order(self.model["order"],task["id"])
        elif task is None:
            self.model["tasks"].append(result)
        else:
            if any(task[k]!=result[k] for k in ("start","end","due","time","priority")):
                forget_order(self.model["order"],task["id"])
            task.update(result)
        self.commit()
        self.grow()

    @objc.python_method
    def grow(self):
        """Grow for overflow after adding tasks, then scroll at the screen edge."""
        frame = self.frame()
        required = self.doc.frame().size.height + 126
        larger = grow_frame(frame, required, self.screen())
        if larger[3] > frame[3]+1:
            self.resize(larger)
            self.owner.save()

    @objc.python_method
    def toggle(self, task):
        """Keep completed tasks available below all active work."""
        task["done"] = not task["done"]
        self.commit()

    @objc.python_method
    def render(self, reset=False):
        """Draw a calendar with a fixed toolbar and vertically scrollable weeks."""
        old = self.scroll.contentView().bounds().origin.y if self.scroll and not reset else 0
        _,_,w,h = self.frame()
        self.size = self.model["font"]
        self.w.setTitle_(self.tr("Calendar"))
        self.root.layer().setBackgroundColor_(color(PAPERS[self.model["paper"]]).CGColor())
        self.canvas.layer().setBackgroundColor_(color(PAPER,.70).CGColor())
        self.canvas.setFrame_(rect(0,0,w,h))
        for child in list(self.canvas.subviews()):
            child.removeFromSuperview()
        edge_rects = [(0,14,6,h-28),(w-6,14,6,h-28),(14,0,w-28,5),(14,h-6,w-28,6),
                      (0,0,14,14),(w-14,0,14,14),(0,h-14,14,14),(w-14,h-14,14,14)]
        for edge,box in zip(self.edges.values(),edge_rects):
            edge.setFrame_(rect(*box))
        weeks = week_rows(self.anchor,self.model["view"],self.week_start)
        self.toolbar(weeks,w)
        self.scroll = scroll(self.canvas,(12,92,w-24,h-126))
        self.doc = Canvas.alloc().initWithFrame_(rect(0,0,w-24,h-126))
        self.scroll.setDocumentView_(self.doc)
        self.cells, self.strips = {}, []
        tasks = [task for task in self.model["tasks"] if self.model["completed"] or not task["done"]]
        self.col_width = (w-24)/7
        layouts = []
        for days in weeks:
            count, pieces = week_layout(tasks,days,self.model["order"])
            lanes = [0]*count
            segments = []
            for task,left,right,row in pieces:
                extra = self.wrap_height(task,days,left,right)
                height = self.size+14+extra+(max(15,self.size) if task["time"] else 0)
                lanes[row] = max(lanes[row],height)
                segments.append((task,left,right,row,extra))
            offsets = [0]
            for height in lanes:
                offsets.append(offsets[-1]+height)
            layouts.append((days,segments,offsets))
        minimum = [37+offsets[-1] for _,_,offsets in layouts]
        available = h-126
        # Share the remaining height between short weeks before enabling scrolling.
        floor = 0
        for index,need in enumerate(sorted(minimum,reverse=True)):
            floor = available/(len(weeks)-index)
            if need <= floor:
                break
            available -= need
        y = 0
        for days,segments,offsets in layouts:
            row_h = max(floor,37+offsets[-1])
            for col,day in enumerate(days):
                self.day_cell(day,col*self.col_width,y,row_h)
            for task,left,right,row,extra in segments:
                self.strip(task,days,left,right,y+31+offsets[row],extra)
            y += row_h
        self.doc.setFrameSize_((w-24,ceil(y)))
        self.doc.scrollPoint_((0,min(old,max(0,y-(h-126)))))
        self.footer(w,h)
        self.w.resetCursorRects()

    @objc.python_method
    def toolbar(self, weeks, w):
        """Keep period navigation and the completed toggle outside the scrolling grid."""
        t = self.tr
        view = self.model["view"]
        bar = panel(self.canvas,(0,0,w,60),color(PAPERS[self.model["paper"]]),cls=Handle)
        bar.model,bar.owner = self.model,self.owner
        button(self.canvas,(8,13,32,32),t("Close Calendar"),self.close,"xmark.circle",15)
        first,last = weeks[0][0],weeks[-1][-1]
        zh = self.owner.state["language"]=="zh"
        if view == "month":
            title = f"{self.anchor.year}年{self.anchor.month}月" if zh else local_date(self.anchor,"MMMM yyyy")
        else:
            title = (f"{first.month}月{first.day}日 – {last.month}月{last.day}日" if zh else
                     local_date(first,"MMMd")+" – "+local_date(last,"MMMd"))+f"  {last.year}"
        label(bar,title,(46,16,w-555,31),19 if view=="month" else 16,.34)
        button(self.canvas,(w-516,14,30,31),t("Previous"),lambda:self.page(-1),"chevron.left",13)
        button(self.canvas,(w-485,14,30,31),t("Next"),lambda:self.page(1),"chevron.right",13)
        choices = panel(self.canvas,(w-439,14,146,32),color("FFFFFF",.4),10)
        for index,mode in enumerate(("month","week")):
            if view==mode:
                panel(choices,(index*71+3,3,69,26),color(BASE),8)
            b=button(choices,(index*71+2,0,71,32),t(mode.title()),lambda mode=mode:self.change("view",mode))
            b.setFont_(A.NSFont.systemFontOfSize_(13))
        locked = self.model["locked"]
        button(self.canvas,(w-290,14,28,32),t("Unlock Position" if locked else "Lock Position"),
               lambda:self.change("locked",not locked),"lock.fill" if locked else "lock.open")
        self.swatch = button(self.canvas,(w-262,14,28,32),t("Paper Color"),self.choose_color)
        self.swatch.setImage_(paper_swatch(self.model["paper"],True))
        self.swatch.setImagePosition_(A.NSImageOnly)
        group = panel(self.canvas,(w-231,17,72,26),color("FFFFFF",.46),9)
        label(group,str(self.size),(22,5,28,18),12,.25,INK,True).setAccessibilityLabel_(t("Font size"))
        for x,delta,title,icon in [(0,-1,"Smaller Text","minus"),(48,1,"Larger Text","plus")]:
            b=button(group,(x,0,24,26),t(title),lambda delta=delta:self.font(delta),icon,13)
            b.setEnabled_(12 <= self.size+delta <= 24)
        completed = self.model["completed"]
        button(self.canvas,(w-157,14,32,32),t("Hide completed" if completed else "Show completed"),
               lambda:self.change("completed",not completed),"checkmark.circle.fill" if completed else "circle",16)
        box = panel(self.canvas,(w-122,13,107,34),color("58694D"),11)
        b = button(box,(0,0,107,34),t("Add Task"),lambda:self.edit(self.anchor.isoformat()))
        b.setAttributedTitle_(A.NSAttributedString.alloc().initWithString_attributes_(
            "＋ "+t("Add Task"),{A.NSForegroundColorAttributeName:A.NSColor.whiteColor(),
                               A.NSFontAttributeName:A.NSFont.systemFontOfSize_weight_(13,.3)}))
        for i,day in enumerate(weeks[0]):
            name = "周"+"一二三四五六日"[day.weekday()] if zh else local_date(day,"EEE")
            label(self.canvas,name,(12+i*(w-24)/7,69,(w-24)/7,20),12,.3,"68635F",True)

    @objc.python_method
    def font(self, delta):
        """Set the local task font independently of other windows."""
        self.change("font",max(12,min(24,self.size+delta)))
        self.grow()

    @objc.python_method
    def choose_color(self):
        """Open the six-color menu below the toolbar swatch."""
        paper_menu(self,self.model["paper"]).popUpMenuPositioningItem_atLocation_inView_(
            None,(0,32),self.swatch)

    def pickPaper_(self, sender):
        """Save the chosen paper for the next calendar session."""
        self.change("paper",str(sender.representedObject()))

    @objc.python_method
    def day_cell(self, day, x, y, height):
        """Add a date cell with a restrained weekday tint and a visible today marker."""
        outside = self.model["view"]=="month" and day.month!=self.anchor.month
        fill = "EEECE6" if outside else ("F7F4EF" if day.weekday()>4 else BASE)
        cell = panel(self.doc,(x+1,y+1,self.col_width-2,height-2),color(fill,.84),6,DayCell)
        cell.planner,cell.day = self,day.isoformat()
        self.cells[cell.day]=cell
        cell.setToolTip_(cell.day+" · "+self.tr("Add Task"))
        today = day==self.today
        if today:
            panel(cell,(6,4,25,22),color("58694D"),10)
        label(cell,str(day.day),(5,6,27,20),13,.3,"FFFFFF" if today else "847F76" if outside else INK,True)

    @objc.python_method
    def wrap_height(self, task, days, left, right):
        """Reserve a second line when the task title exceeds the visible width."""
        last = next((i for i in range(left,right+1)
                     if task["end"] and days[i].isoformat()==task["due"]),None)
        width = self.col_width*((last if last is not None else right)-left+1)
        width -= 57 if last is not None else 43
        title = A.NSString.stringWithString_(task["content"].replace("\n"," "))
        font = A.NSFont.systemFontOfSize_weight_(self.size,.12)
        return ceil(self.size*1.3) if title.sizeWithAttributes_({A.NSFontAttributeName:font}).width > width else 0

    @objc.python_method
    def strip(self, task, days, left, right, y, extra):
        """Create one draggable task bar and mark its due column independently."""
        start,end = interval(task)
        width = self.col_width*(right-left+1)-10
        bg,accent,ink = COLORS[task["priority"]]
        if task["done"]:
            bg,accent,ink="E9E7E1","969289","65635B"
        height = self.size+11+extra+(max(15,self.size) if task["time"] else 0)
        v=panel(self.doc,(left*self.col_width+5,y,width,height),color(bg),6,TaskStrip)
        v.planner,v.task = self,task
        self.strips.append(v)
        panel(v,(0,0,4,height),color(accent),1)
        label(v,"✓" if task["done"] else "○",(4,3+(self.size-16)/2,19,22),16,.2,ink,True)
        time = local_time(task["time"])
        if time:
            label(v,time,(24,self.size+6+extra,width-26,max(15,self.size)+4),min(13,max(11,self.size-4)),.1,ink)
        text = task["content"].replace("\n"," ")
        due_col = next((i for i in range(left,right+1) if days[i].isoformat()==task["due"]),None)
        mark = due_col is not None and bool(task["end"])
        title = label(v,text,(24,4,max(12,width-(44 if mark else 29)),self.size+6+extra),self.size,.12,INK)
        title.setMaximumNumberOfLines_(2)
        title.cell().setWraps_(True)
        title.cell().setLineBreakMode_(A.NSLineBreakByWordWrapping)
        title.cell().setTruncatesLastVisibleLine_(True)
        if task["done"]:
            title.setAttributedStringValue_(A.NSAttributedString.alloc().initWithString_attributes_(
                text,{A.NSStrikethroughStyleAttributeName:1,A.NSFontAttributeName:title.font(),
                      A.NSForegroundColorAttributeName:color(ink)}))
        if mark:
            mx = (due_col-left+1)*self.col_width-28
            title.setFrameSize_((max(12,mx-25),self.size+6+extra))
            panel(v,(mx,0,17,self.size+8),color(bg),4)
            label(v,"◆",(mx,4,17,self.size+6),13,.2,ink,True)
        hint = self.tr(task["priority"].title())+" · "+time+" "+text
        if task["due"]:
            hint += "\n"+self.tr("Due")+" "+task["due"]
        if task["end"]:
            hint += "\n"+start+" – "+end
        v.setToolTip_(hint)

    @objc.python_method
    def footer(self,w,h):
        """Explain priority colors and the range deadline marker."""
        for i,level in enumerate(COLORS):
            panel(self.canvas,(22+i*79,h-21,9,9),color(COLORS[level][1]),4.5)
            label(self.canvas,self.tr(level.title()),(37+i*79,h-25,60,20),12,0,"635E57")
        label(self.canvas,"◆  "+self.tr("Due"),(264,h-25,102,20),12,0,"635E57")
        label(self.canvas,self.tr("Click a day to add a task"),(w-235,h-25,220,20),12,0,"635E57",True)

    @objc.python_method
    def pointer(self):
        """Map the current global pointer to the scrollable document."""
        point = self.w.convertPointFromScreen_(A.NSEvent.mouseLocation())
        return self.doc.convertPoint_fromView_(point,None)

    @objc.python_method
    def day_at(self,p):
        """Find the target date in the current grid, including adjacent months."""
        for day,cell in self.cells.items():
            if A.NSPointInRect(p,A.NSInsetRect(cell.frame(),-1,-1)):
                return day
        return None

    @objc.python_method
    def target(self,strip,p):
        """Return the nearest row and whether the pointer is below its midpoint."""
        day = self.day_at(p)
        if not day:
            return None, None, False
        box = self.cells[day].frame()
        candidates = [v for v in self.strips if visible_in_column(v,p.x)
                      and A.NSMinY(box) <= A.NSMidY(v.frame()) < A.NSMaxY(box)
                      and v.task["done"] == strip.task["done"]]
        peer = min(candidates,key=lambda v: abs(A.NSMidY(v.frame())-p.y),default=None)
        return day,peer,bool(peer and p.y>A.NSMidY(peer.frame()))

    @objc.python_method
    def preview(self,strip,p):
        """Highlight a new day or draw a priority-colored insertion line."""
        day = self.day_at(p)
        self.clear_preview()
        if not day:
            return
        cell = self.cells[day]
        self.highlight = cell
        cell.layer().setBorderWidth_(2)
        cell.layer().setBorderColor_(color("788769").CGColor())
        strip.setAlphaValue_(.55)
        if day == strip.source:
            _,peer,after = self.target(strip,p)
            if peer and peer is not strip:
                y = A.NSMaxY(peer.frame()) if after else peer.frame().origin.y-2
                self.guide = panel(self.doc,(cell.frame().origin.x+4,y,self.col_width-8,2),
                                   color(COLORS[peer.task["priority"]][1]),1)

    @objc.python_method
    def clear_preview(self):
        """Remove transient drop artwork."""
        if self.highlight is not None:
            self.highlight.layer().setBorderWidth_(0)
            self.highlight = None
        if self.guide is not None:
            self.guide.removeFromSuperview()
            self.guide = None

    @objc.python_method
    def drop(self,strip,p):
        """Commit a valid in-grid move, leaving an out-of-bounds drop unchanged."""
        self.clear_preview()
        strip.setAlphaValue_(1)
        if not A.NSPointInRect(p,self.doc.visibleRect()):
            return
        day,peer,after = self.target(strip,p)
        if not day or not strip.source:
            return
        move_task(self.model,strip.task,strip.source,day,peer.task if peer else None,after)
        self.commit()


def visible_in_column(view,x):
    """Test horizontal overlap with a task including the gaps on either edge."""
    return A.NSMinX(view.frame())-5 <= x < A.NSMaxX(view.frame())+5
