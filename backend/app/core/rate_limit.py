import time
from collections import defaultdict, deque
from threading import Lock

from app.core.config import get_settings
from app.core.errors import AppError

_hits: dict[str, deque] = defaultdict(deque)
_lock = Lock()


def hit(key: str, limit: int, window: int) -> None:
    """Allow `limit` calls per `window` seconds for this key (in-memory, single process)."""
    if not get_settings().rate_limit_enabled:
        return
    now = time.monotonic()
    with _lock:
        if len(_hits) > 10_000:  # drop stale keys so memory cannot grow forever
            for k in [k for k, q in _hits.items() if not q or q[-1] < now - 3600]:
                del _hits[k]
        queue = _hits[key]
        while queue and queue[0] <= now - window:
            queue.popleft()
        if len(queue) >= limit:
            retry = int(window - (now - queue[0])) + 1
            raise AppError(429, "Too many requests. Please wait a moment and try again.",
                           headers={"Retry-After": str(retry)})
        queue.append(now)


def reset() -> None:
    with _lock:
        _hits.clear()
