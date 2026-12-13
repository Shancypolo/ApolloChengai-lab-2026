import tempfile
from pathlib import Path
import unittest

from jnotes_store import grow_frame, resized, display_order, Store, create, add_item, fit, initial, toggle


class NotebookTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir="UserData")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.store = Store(self.folder)
        self.addCleanup(self.store.close)

    def test_reuse(self):
        s = initial()
        for kind in ["sticky", "list", "sticky"]:
            create(s, kind, 0, 0)
        del s["notes"][1]
        self.assertEqual(create(s, "sticky", 0, 0)["number"], 2)

    def test_round_trip(self):
        s = self.store
        note = create(s.state, "sticky", -340, 6)
        note.update(text="你好 👋\nTomorrow", locked=True, paper="Taupe")
        s.state["language"] = "zh"
        s.save()
        self.assertIn("你好 👋", s.path.read_text())
        s.close()
        s.__init__(self.folder)
        self.assertEqual(s.state["notes"][0], note)
        self.assertEqual(s.state["language"], "zh")

    def test_conflict(self):
        self.store.save()
        self.store.path.write_text("external change")
        with self.assertRaises(OSError):
            self.store.save()
        self.assertEqual(self.store.path.read_text(), "external change")

    def test_exclusive(self):
        with self.assertRaises(BlockingIOError):
            Store(self.folder)

    def test_invalid(self):
        self.store.state["notes"].append({})
        with self.assertRaises(KeyError):
            self.store.save()
        self.assertFalse(self.store.path.exists())

    def test_checklist(self):
        items = []
        for text in "ab":
            items[add_item(items)]["text"] = text
        toggle(items, 0)
        items[add_item(items)]["text"] = "c"
        self.assertEqual([items[i]["text"] for i in display_order(items)], ["b", "c", "a"])
        toggle(items, 0)
        self.assertEqual(display_order(items), [0, 1, 2])
        self.assertFalse(any(i["done"] for i in items))

    def test_restore_original_positions(self):
        items = create(self.store.state, "list", 0, 0)["items"]
        for text in "ABCD":
            items[add_item(items)]["text"] = text
        toggle(items, 2)
        toggle(items, 0)
        self.store.save()
        self.store.close()
        self.store.__init__(self.folder)
        rows = self.store.state["notes"][0]["items"]
        toggle(rows, 0)
        self.assertEqual(display_order(rows), [0, 1, 3, 2])
        toggle(rows, 2)
        self.assertEqual(display_order(rows), [0, 1, 2, 3])

    def test_resize_limits(self):
        screen = (0, 30, 1280, 780)
        f = (100, 90, 260, 260)
        self.assertEqual(grow_frame(f, 460, screen), (100, 30, 260, 460))
        self.assertEqual(grow_frame(f, 1500, screen), (100, 30, 260, 780))
        self.assertEqual(resized(f, "lt", 600, 900, screen), (126, 90, 234, 720))
        self.assertEqual(resized(f, "rb", 1200, 600, screen), (100, 210, 1180, 140))

    def test_monitors(self):
        screen = [(0, 30, 1280, 780)]
        self.assertEqual(fit(-650, 200, 260, 260, screen), (0, 200))
        self.assertEqual(fit(-650, 200, 260, 260, screen+[(-1024,0,1024,800)]), (-650,200))
