import time
from collections import defaultdict, deque

hits: dict[str, deque] = defaultdict(deque)


def allow(key: str, limit: int, seconds: int) -> bool:
    now = time.monotonic()
    queue = hits[key]
    while queue and now - queue[0] > seconds:
        queue.popleft()
    if len(queue) >= limit:
        return False
    queue.append(now)
    return True