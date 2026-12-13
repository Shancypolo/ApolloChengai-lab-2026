"""Native modal task editor with explicitly optional dates and time."""
from datetime import date
import AppKit as A
from .desktop_sheet_and_tray_views import color, panel, label, place, rect, PAPER, INK
from .calendar_schedule import make_task

TRANSLATIONS = {
    "Calendar":"日历", "Today":"今天", "Month":"月", "Week":"周",
    "Show completed":"显示已完成",
    "High":"高", "Mid":"中", "Low":"低", "Add Task":"添加任务", "Edit Task":"编辑任务",
    "Task":"任务", "Due date":"截止日期", "Time":"时间", "Priority":"优先级",
    "Start date":"开始日期", "End date":"结束日期", "Save":"保存", "Completed":"已完成",
    "What needs doing?":"要做什么？", "Enter task content.":"请输入任务内容。",
    "End must be on or after start.":"结束日期不能早于开始日期。",
    "Delete task?":"删除任务？", "Close Calendar":"关闭日历", "Previous":"上一个",
    "Next":"下一个",
    "Click a day to add a task":"点按日期添加任务", "Hide completed":"隐藏已完成",
    "An end date alone starts today.":"只选结束日期时，从今天开始。",
    "Choose an end date for this start.":"设置开始日期后，请选择结束日期。",
    "Choose at least one date.":"请至少选择一个日期。", "Due":"截止",
}


class DateSwitch(A.NSButton):
    """Enable a neighboring picker only when its value is included."""
    def switchDate_(self, sender):
        """Preserve the value while toggling whether it will be saved."""
        self.picker.setEnabled_(bool(self.state()))


def picker(parent, title, value, y, clock=False, fallback=None):
    """Pair a native date or time field with a separate inclusion checkbox."""
    check = DateSwitch.alloc().initWithFrame_(rect(0,0,155,28))
    check.setButtonType_(A.NSButtonTypeSwitch)
    check.setTitle_(title)
    check.setTarget_(check)
    check.setAction_("switchDate:")
    check.setState_(int(bool(value)))
    place(parent, check, (24, y, 155, 28))
    control = A.NSDatePicker.alloc().initWithFrame_(rect(186, y, 202, 28))
    control.setDatePickerStyle_(A.NSTextFieldAndStepperDatePickerStyle)
    control.setDatePickerElements_(A.NSHourMinuteDatePickerElementFlag if clock else A.NSYearMonthDayDatePickerElementFlag)
    control.setBezeled_(True)
    control.setDrawsBackground_(True)
    fmt = A.NSDateFormatter.alloc().init()
    fmt.setLocale_(A.NSLocale.localeWithLocaleIdentifier_("en_US_POSIX"))
    fmt.setDateFormat_("HH:mm" if clock else "yyyy-MM-dd")
    initial = value or ("09:00" if clock else fallback or date.today().isoformat())
    control.setDateValue_(fmt.dateFromString_(initial))
    control.setAccessibilityLabel_(title)

    check.picker = control
    check.switchDate_(check)
    parent.addSubview_(control)
    return check, control, fmt


def edit_task(owner, day="", task=None):
    """Return a validated replacement, a delete request, or None if cancelled."""
    tr = owner.tr
    values = task or {"due":day}
    dialog = A.NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
        rect(0,0,414,448), A.NSWindowStyleMaskTitled, A.NSBackingStoreBuffered, False)
    dialog.setReleasedWhenClosed_(False)
    dialog.setHidesOnDeactivate_(False)
    dialog.setAppearance_(A.NSAppearance.appearanceNamed_(A.NSAppearanceNameAqua))
    dialog.setTitle_(tr("Edit Task" if task else "Add Task"))
    body = panel(None, (0,0,414,448), color(PAPER))
    dialog.setContentView_(body)
    field = A.NSTextField.alloc().initWithFrame_(rect(22,19,370,58))
    field.setFont_(A.NSFont.systemFontOfSize_(owner.model["font"]))
    field.setStringValue_(values.get("content",""))
    field.setPlaceholderString_(tr("What needs doing?"))
    field.setAccessibilityLabel_(tr("Task"))
    field.cell().setWraps_(True)
    body.addSubview_(field)
    label(body, tr("Priority"), (26,99,124,24),14)
    priorities = ("low","mid","high")
    priority = A.NSSegmentedControl.segmentedControlWithLabels_trackingMode_target_action_(
        [tr(p.title()) for p in priorities], A.NSSegmentSwitchTrackingSelectOne, None, None)
    priority.setSelectedSegment_(priorities.index(values.get("priority","low")))
    place(body,priority,(184,92,207,32))
    controls = {}
    for i,(key,title) in enumerate([("due","Due date"),("time","Time"),("start","Start date"),("end","End date")]):
        controls[key] = picker(body,tr(title),values.get(key),137+40*i,key=="time",day)
    label(body,tr("An end date alone starts today."),(26,301,370,22),12,0,"68645D")
    complete = A.NSButton.checkboxWithTitle_target_action_(tr("Completed"),None,None)
    complete.setState_(int(values.get("done",False)))
    place(body,complete,(23,329,250,26))
    message = label(body,"",(25,361,365,22),12,0,"963E31")
    for text,code,x,key in [("Delete",3,16,""),("Cancel",2,180,"\x1b"),("Save",1,288,"\r")]:
        if code == 3 and not task:
            continue
        b = A.NSButton.buttonWithTitle_target_action_(tr(text),owner,"finishEditor:")
        b.setTag_(code)
        b.setKeyEquivalent_(key)
        place(body,b,(x,391,107,34))
    dialog.center()
    A.NSApp.activateIgnoringOtherApps_(True)
    dialog.makeKeyAndOrderFront_(None)
    dialog.makeFirstResponder_(field)
    try:
        while True:
            outcome = A.NSApp.runModalForWindow_(dialog)
            if outcome == 3:
                return "delete"
            if outcome != 1:
                return None
            dialog.makeFirstResponder_(None)
            data = {k: str(fmt.stringFromDate_(control.dateValue())) if check.state() else ""
                    for k,(check,control,fmt) in controls.items()}
            try:
                result = make_task(str(field.stringValue()), priority=priorities[priority.selectedSegment()],
                                   done=bool(complete.state()), **data)
                if task:
                    result["id"] = task["id"]
                return result
            except ValueError as exc:
                message.setStringValue_(tr(str(exc)))
                dialog.makeFirstResponder_(field)
    finally:
        dialog.orderOut_(None)
        dialog.close()
