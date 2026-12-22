from collections import defaultdict, deque
import threading
import time


class InMemoryRateLimiter:
    """Small per-process limiter for a single instance.

    Production deployments with multiple workers should replace this with a shared
    Redis-backed limiter so limits apply across all workers.
    """

    def __init__(self):
        self._events = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= limit:
                retry_after = max(1, int(events[0] + window_seconds - now) + 1)
                return False, retry_after
            events.append(now)
            return True, 0


limiter = InMemoryRateLimiter()


def limit_for_request(path: str, method: str):
    if method != "POST":
        return None
    if path in {"/api/auth/login", "/admin/login"}:
        return "login", 10, 60
    if path == "/api/auth/register":
        return "registration", 5, 3600
    if path == "/api/orders/repair":
        return "repair", 5, 3600
    if path == "/api/orders/":
        return "public-order", 20, 60
    if path == "/api/reviews/":
        return "review", 10, 3600
    return None
