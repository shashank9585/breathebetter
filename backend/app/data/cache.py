"""TTL cache with freshness metadata and simple circuit breaker."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass
class CachedValue(Generic[T]):
    data: T
    fetched_at: float  # Unix timestamp
    source: str
    ttl_seconds: float

    @property
    def age_seconds(self) -> float:
        return time.time() - self.fetched_at

    @property
    def is_stale(self) -> bool:
        return self.age_seconds > self.ttl_seconds

    @property
    def freshness_label(self) -> str:
        if self.source == "demo":
            return "demo"
        if self.age_seconds < 60:
            return "live"
        if not self.is_stale:
            return "cached"
        return "stale"


class CircuitBreaker:
    """Open after max_failures consecutive failures; half-open after reset_seconds."""

    def __init__(self, max_failures: int = 5, reset_seconds: float = 60.0):
        self.max_failures = max_failures
        self.reset_seconds = reset_seconds
        self._failures = 0
        self._opened_at: float | None = None
        self._lock = threading.Lock()

    @property
    def is_open(self) -> bool:
        with self._lock:
            if self._opened_at is None:
                return False
            if time.time() - self._opened_at >= self.reset_seconds:
                return False  # half-open: allow one attempt
            return True

    def record_success(self) -> None:
        with self._lock:
            self._failures = 0
            self._opened_at = None

    def record_failure(self) -> None:
        with self._lock:
            self._failures += 1
            if self._failures >= self.max_failures:
                self._opened_at = time.time()

    @property
    def state(self) -> str:
        if self.is_open:
            return "open"
        if self._opened_at is not None:
            return "half-open"
        return "closed"


class TTLCache(Generic[T]):
    """Thread-safe TTL cache keyed by string."""

    def __init__(self, ttl_seconds: float = 600.0):
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, CachedValue[T]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> CachedValue[T] | None:
        with self._lock:
            v = self._store.get(key)
            return v  # May be stale; caller decides

    def set(self, key: str, data: T, source: str) -> CachedValue[T]:
        cv = CachedValue(
            data=data, fetched_at=time.time(), source=source, ttl_seconds=self.ttl_seconds
        )
        with self._lock:
            self._store[key] = cv
        return cv

    def invalidate(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)
