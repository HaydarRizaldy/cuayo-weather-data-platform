"""HTTP fetching with retries (failure scenarios F1 and F2 in the PRD).

- Timeouts, connection errors and 5xx are retried with exponential backoff + jitter.
- 429 honours Retry-After (capped) before retrying.
- Other 4xx are not retried: they won't fix themselves.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass

import httpx

from ingestion.config import USER_AGENT

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


@dataclass
class FetchResult:
    status: int
    text: str
    attempts: int


class FetchError(Exception):
    def __init__(self, message: str, attempts: int, status: int | None = None):
        super().__init__(message)
        self.attempts = attempts
        self.status = status


def _retry_after_seconds(resp: httpx.Response, cap: float) -> float | None:
    value = resp.headers.get("Retry-After")
    if value is None:
        return None
    try:
        return min(float(value), cap)
    except ValueError:
        return None


class RateLimiter:
    """Thread-safe cap on request starts (every attempt, retries included) per rolling
    window. BMKG allows 60 requests per minute per IP. Budget (docs/compliance/BMKG.md):
    forecast collector <= 45/min + earthquake collector <= 9 (3 feeds x 3 attempts) = 54,
    leaving margin for GitHub runners sharing IPs."""

    def __init__(
        self, max_calls: int = 50, window_s: float = 60.0, clock=time.monotonic, sleep=time.sleep
    ):
        import threading
        from collections import deque

        self.max_calls, self.window_s = max_calls, window_s
        self._clock, self._sleep = clock, sleep
        self._starts: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = self._clock()
                while self._starts and now - self._starts[0] >= self.window_s:
                    self._starts.popleft()
                if len(self._starts) < self.max_calls:
                    self._starts.append(now)
                    return
                wait = self.window_s - (now - self._starts[0])
            self._sleep(max(wait, 0.01))


def fetch(
    client: httpx.Client,
    url: str,
    params: dict | None = None,
    *,
    max_attempts: int = 3,
    base_delay: float = 2.0,
    max_delay: float = 60.0,
    sleep=time.sleep,
    limiter: RateLimiter | None = None,
) -> FetchResult:
    """GET with retries. With a `limiter`, EVERY attempt (retries too) waits for a slot,
    so retries during an outage can't push us past the source's per-minute limit."""
    last_error = "unknown error"
    last_status: int | None = None
    for attempt in range(1, max_attempts + 1):
        if limiter is not None:
            limiter.acquire()
        try:
            resp = client.get(url, params=params)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_error, last_status = f"{type(exc).__name__}: {exc}", None
            wait = None
        else:
            if resp.status_code < 400:
                return FetchResult(resp.status_code, resp.text, attempt)
            last_error, last_status = f"HTTP {resp.status_code}", resp.status_code
            if resp.status_code not in RETRYABLE_STATUS:
                raise FetchError(last_error, attempt, last_status)
            wait = _retry_after_seconds(resp, max_delay) if resp.status_code == 429 else None
        if attempt < max_attempts:
            if wait is None:
                wait = min(max_delay, base_delay * 2 ** (attempt - 1)) * (0.5 + random.random())
            sleep(wait)
    raise FetchError(
        f"gave up after {max_attempts} attempts: {last_error}", max_attempts, last_status
    )


def make_client(timeout: float = 20.0) -> httpx.Client:
    # BMKG's old api.bmkg.go.id host now 301-redirects to www.bmkg.go.id.
    return httpx.Client(timeout=timeout, follow_redirects=True, headers={"User-Agent": USER_AGENT})
