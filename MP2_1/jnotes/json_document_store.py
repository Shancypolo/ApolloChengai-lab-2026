"""Exclusive access and atomic UTF-8 persistence for one local notebook."""
import fcntl
import json
import os
from pathlib import Path
import tempfile
from typing import Optional

from .note_and_task_model import Notebook, initial, validate, upgrade


class Store:
    """Own the directory lock, editable notebook and last successfully read bytes."""

    state: Notebook
    """In-memory document shared with the application controller."""

    raw: Optional[bytes]
    """Last persisted JSON for conflict detection, or None before the first save."""

    def __init__(self, directory: Path) -> None:
        """Acquire an exclusive directory lock and validate the existing notebook before editing."""
        self.path = Path(directory) / "J Notes.json"
        self.lock = os.open(directory, os.O_RDONLY)
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.raw = self.read()
            self.state = initial() if self.raw is None else json.loads(self.raw)
            upgrade(self.state)
            validate(self.state)
        except Exception:
            self.close()
            raise

    def read(self) -> Optional[bytes]:
        """Read the exact JSON bytes, returning None only when the file does not exist."""
        try:
            return self.path.read_bytes()
        except FileNotFoundError:
            return None

    def save(self) -> None:
        """Reject outside edits and atomically replace the JSON after flushing it to disk."""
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

    def close(self) -> None:
        """Release the directory descriptor and its advisory lock."""
        os.close(self.lock)
