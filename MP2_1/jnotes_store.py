"""J Notes document model. Coordinates are in macOS screen points."""
import fcntl
import json
import os
from pathlib import Path
import tempfile

PAPERS = {
    "Oat": "E3DDD3", "Sage": "A3B18A", "Mist Blue": "B0B7C6",
    "Dusty Mauve": "C8B6C6", "Taupe": "C4AFA1", "Clay": "DAD7CD",
}


def initial():
    return {"version": 1, "language": "en", "font": 16,
            "tray": {"x": 0, "y": 0, "collapsed": False}, "notes": []}


def create(state, kind, x, y):
    used = {n["number"] for n in state["notes"]}
    number = next(i for i in range(1, len(used)+2) if i not in used)
    note = dict(number=number, kind=kind, x=x, y=y, locked=False,
                paper="Oat" if kind == "sticky" else "Sage")
    if kind == "sticky":
        note["text"] = ""
    else:
        note["items"] = []
    state["notes"].append(note)
    return note


def fit(x, y, width, height, screens):
    def inside(rect):
        left, bottom, w, h = rect
        return (max(left, min(x, left+w-width)), max(bottom, min(y, bottom+h-height)))
    return min(map(inside, screens), key=lambda p: (p[0]-x)**2 + (p[1]-y)**2)


def validate(data):
    def position(obj):
        return all(isinstance(obj[k], (float, int)) and abs(obj[k]) < 1e7 for k in ("x", "y"))
    if (data["version"] != 1 or data["language"] not in ("en", "zh")
            or data["font"] not in range(12, 25) or not position(data["tray"])
            or not isinstance(data["tray"]["collapsed"], bool)
            or not isinstance(data["notes"], list)):
        raise ValueError("Invalid J Notes settings")
    used = set()
    for n in data["notes"]:
        num = n["number"]
        if (type(num) is not int or num < 1 or num in used or not position(n)
                or n["paper"] not in PAPERS or not isinstance(n["locked"], bool)):
            raise ValueError("Invalid note")
        if (n.get("font", data["font"]) not in range(12, 25)
                or not 234 <= n.get("width", 260) <= 100000
                or not 140 <= n.get("height", 260) <= 100000):
            raise ValueError("Invalid sheet size")
        used.add(num)
        if n["kind"] == "sticky" and isinstance(n["text"], str):
            continue
        if n["kind"] != "list" or not isinstance(n["items"], list) or not all(
                isinstance(i["text"], str) and isinstance(i["done"], bool) for i in n["items"]):
            raise ValueError("Invalid checklist")


class Store:
    def __init__(self, directory):
        self.path = Path(directory) / "J Notes.json"
        self.lock = os.open(directory, os.O_RDONLY)
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.raw = self.read()
            self.state = initial() if self.raw is None else json.loads(self.raw)
            validate(self.state)
        except Exception:
            self.close()
            raise

    def read(self):
        try:
            return self.path.read_bytes()
        except FileNotFoundError:
            return None

    def save(self):
        validate(self.state)
        content = (json.dumps(self.state, indent=2, ensure_ascii=False)+"\n").encode()
        if self.read() != self.raw:
            raise OSError("J Notes.json changed outside the app. Save your edits separately before restarting.")
        if self.raw == content:
            return
        with tempfile.NamedTemporaryFile(dir=self.path.parent, suffix=".json", delete=False) as f:
            try:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
                os.replace(f.name, self.path)
                self.raw = content
            finally:
                Path(f.name).unlink(missing_ok=True)

    def close(self):
        os.close(self.lock)


def toggle(items, index):
    item = items[index]
    item["done"] = not item["done"]


def display_order(items):
    """Keep the JSON in creation order. Only the view groups completed tasks."""
    return sorted(range(len(items)), key=lambda i: items[i]["done"])


def add_item(items):
    items.append({"text": "", "done": False})
    return len(items)-1


def resized(frame, edges, dx, dy, screen):
    x, y, width, height = frame
    left, bottom, sw, sh = screen
    right, top = x+width, y+height
    if "l" in edges:
        x = max(left, min(x+dx, right-234))
    if "r" in edges:
        right = min(left+sw, max(right+dx, x+234))
    if "b" in edges:
        y = max(bottom, min(y+dy, top-140))
    if "t" in edges:
        top = min(bottom+sh, max(top+dy, y+140))
    return x, y, right-x, top-y


def grow_frame(frame, required, screen):
    x, y, width, height = frame
    wanted = min(screen[3], max(height, required))
    return x, max(screen[1], y+height-wanted), width, wanted
