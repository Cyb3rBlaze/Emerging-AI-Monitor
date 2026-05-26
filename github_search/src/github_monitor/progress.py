from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
import sys

ProgressCallback = Callable[[str], None]


class ConsoleProgress:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def __call__(self, message: str) -> None:
        if not self.enabled:
            return
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {message}", file=sys.stderr, flush=True)


def null_progress(message: str) -> None:
    return None
