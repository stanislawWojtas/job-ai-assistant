import time
from collections import deque
from threading import Lock


class RateLimiter:
    """
    Sliding window limit of requests per key, kept in the memory of the process.
    The backend runs as one process, so no shared store (e.g. Redis) is needed; counters reset on restart
    """

    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = {}
        # FastAPI runs sync endpoints in a thread pool, so requests can check the same key at once
        self._lock = Lock()

    def allow(self, key: str) -> bool:
        """
        Records the request and returns False if the key already used up its limit in the window
        """
        now = time.monotonic()
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= now - self.window_seconds:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)
            return True

