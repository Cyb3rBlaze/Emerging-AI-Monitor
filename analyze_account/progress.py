from __future__ import annotations

import sys
import time
from collections.abc import Iterable, Iterator
from typing import TypeVar


T = TypeVar("T")
_LINE_ACTIVE = False


def log(message: str) -> None:
    global _LINE_ACTIVE
    if _LINE_ACTIVE:
        sys.stdout.write("\n")
        _LINE_ACTIVE = False
    print(f"[{time.strftime('%H:%M:%S')}] {message}", flush=True)


class Progress:
    def __init__(self, label: str, total: int, *, width: int = 28):
        self.label = label
        self.total = max(0, total)
        self.width = width
        self.start = time.monotonic()
        self.current = 0

    def update(self, current: int, detail: str = "") -> None:
        global _LINE_ACTIVE
        self.current = current
        elapsed = time.monotonic() - self.start
        if self.total:
            fraction = min(1.0, current / self.total)
            filled = int(self.width * fraction)
            bar = "#" * filled + "-" * (self.width - filled)
            prefix = f"{self.label} [{bar}] {current}/{self.total} {fraction * 100:5.1f}%"
        else:
            prefix = f"{self.label} {current}"
        suffix = f" elapsed={elapsed:0.1f}s"
        if detail:
            suffix += f" | {detail[:80]}"
        sys.stdout.write("\r" + prefix + suffix)
        sys.stdout.flush()
        _LINE_ACTIVE = True

    def finish(self, detail: str = "") -> None:
        global _LINE_ACTIVE
        self.update(self.total or self.current, detail)
        sys.stdout.write("\n")
        sys.stdout.flush()
        _LINE_ACTIVE = False


def track(items: Iterable[T], label: str, *, total: int | None = None) -> Iterator[T]:
    sequence = list(items) if total is None else items
    item_count = len(sequence) if total is None else total
    progress = Progress(label, item_count)
    for index, item in enumerate(sequence, start=1):
        progress.update(index, str(item))
        yield item
    progress.finish()
