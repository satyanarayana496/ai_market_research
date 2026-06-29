from __future__ import annotations
import hashlib, signal
from collections import Counter
from contextlib import contextmanager
from typing import Any

_BLOCKED = ["insider trading", "market manipulation", "pump and dump"]


class LoopDetector:
    def __init__(self, threshold: int = 3):
        self.threshold = threshold
        self._c: Counter = Counter()

    def record(self, action: str) -> None:
        fp = hashlib.md5(action.strip().encode()).hexdigest()
        self._c[fp] += 1
        if self._c[fp] >= self.threshold:
            raise RuntimeError(f"Agent loop detected ({self._c[fp]}×). Aborting.")

    def reset(self) -> None:
        self._c.clear()


def check_safety(text: str) -> tuple[bool, str]:
    low = text.lower()
    for p in _BLOCKED:
        if p in low:
            return False, f"Blocked: contains '{p}'"
    return True, ""


@contextmanager
def agent_timeout(seconds: int):
    def _h(s: int, f: Any) -> None:
        raise TimeoutError(f"Agent exceeded {seconds}s")
    signal.signal(signal.SIGALRM, _h)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
