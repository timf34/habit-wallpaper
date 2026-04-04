import time
from collections import defaultdict


class RateLimiter:
    """Simple in-memory IP-based rate limiter.

    Args:
        max_requests: Maximum requests allowed per window.
        window_seconds: Time window in seconds.
    """

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self._max = max_requests
        self._window = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, ip: str) -> bool:
        """Check if a request from this IP is allowed.

        Args:
            ip: The client IP address.

        Returns:
            True if the request is within rate limits.
        """
        now = time.monotonic()
        cutoff = now - self._window
        timestamps = self._requests[ip]
        self._requests[ip] = [t for t in timestamps if t > cutoff]
        if len(self._requests[ip]) >= self._max:
            return False
        self._requests[ip].append(now)
        return True
