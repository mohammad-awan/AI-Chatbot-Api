from collections import defaultdict, deque
from time import time
from threading import Lock

from fastapi import HTTPException, status

from app.core.config import settings

_rate_limit_store: dict[int, deque[float]] = defaultdict(deque)
_lock = Lock()


def enforce_chat_rate_limit(user_id: int) -> None:
    now = time()
    window_start = now - settings.CHAT_RATE_LIMIT_WINDOW_SECONDS

    with _lock:
        requests = _rate_limit_store[user_id]

        while requests and requests[0] < window_start:
            requests.popleft()

        if len(requests) >= settings.CHAT_RATE_LIMIT:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
            )

        requests.append(now)


def reset_rate_limits() -> None:
    with _lock:
        _rate_limit_store.clear()