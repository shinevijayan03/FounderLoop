"""Cross-process ownership lock for the local SQLite writer."""

from __future__ import annotations

import importlib
import os
from pathlib import Path
from typing import Any, BinaryIO


class WriterLockError(RuntimeError):
    """Raised when another FounderLoop API process owns the writer lease."""


class SingleWriterLock:
    """Hold an operating-system file lock for one API writer process."""

    def __init__(self, database_path: str | Path) -> None:
        database = Path(database_path)
        self.path = database.with_name(f"{database.name}.writer.lock")
        self._handle: BinaryIO | None = None

    def acquire(self) -> None:
        if self._handle is not None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = self.path.open("a+b")
        try:
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            self._lock(handle)
            handle.seek(0)
            handle.truncate()
            handle.write(str(os.getpid()).encode("ascii"))
            handle.flush()
        except Exception:
            handle.close()
            raise
        self._handle = handle

    def release(self) -> None:
        handle = self._handle
        if handle is None:
            return
        try:
            self._unlock(handle)
        finally:
            handle.close()
            self._handle = None

    def _lock(self, handle: BinaryIO) -> None:
        try:
            if os.name == "nt":
                backend: Any = importlib.import_module("msvcrt")
                backend.locking(handle.fileno(), backend.LK_NBLCK, 1)
            else:
                backend = importlib.import_module("fcntl")
                backend.flock(handle.fileno(), backend.LOCK_EX | backend.LOCK_NB)
        except OSError as exc:
            raise WriterLockError(
                f"FounderLoop writer lock is already held for {self.path}"
            ) from exc

    @staticmethod
    def _unlock(handle: BinaryIO) -> None:
        handle.seek(0)
        if os.name == "nt":
            backend: Any = importlib.import_module("msvcrt")
            backend.locking(handle.fileno(), backend.LK_UNLCK, 1)
        else:
            backend = importlib.import_module("fcntl")
            backend.flock(handle.fileno(), backend.LOCK_UN)
