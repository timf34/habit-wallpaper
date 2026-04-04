import time

from server.rate_limit import RateLimiter


def test_allows_under_limit() -> None:
    limiter = RateLimiter(max_requests=3, window_seconds=3600)
    assert limiter.is_allowed("1.2.3.4") is True
    assert limiter.is_allowed("1.2.3.4") is True
    assert limiter.is_allowed("1.2.3.4") is True


def test_blocks_over_limit() -> None:
    limiter = RateLimiter(max_requests=2, window_seconds=3600)
    assert limiter.is_allowed("1.2.3.4") is True
    assert limiter.is_allowed("1.2.3.4") is True
    assert limiter.is_allowed("1.2.3.4") is False


def test_different_ips_independent() -> None:
    limiter = RateLimiter(max_requests=1, window_seconds=3600)
    assert limiter.is_allowed("1.1.1.1") is True
    assert limiter.is_allowed("2.2.2.2") is True
    assert limiter.is_allowed("1.1.1.1") is False


def test_window_expires() -> None:
    limiter = RateLimiter(max_requests=1, window_seconds=1)
    assert limiter.is_allowed("1.2.3.4") is True
    assert limiter.is_allowed("1.2.3.4") is False
    time.sleep(1.1)
    assert limiter.is_allowed("1.2.3.4") is True
