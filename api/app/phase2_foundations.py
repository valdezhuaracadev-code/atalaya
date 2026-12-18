import os
import time
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class ValkeyConfig:
    url: str | None
    configured: bool

    @classmethod
    def from_env(cls) -> "ValkeyConfig":
        url = os.getenv("VALKEY_URL")
        return cls(url=url, configured=bool(url))


def ping_valkey(url: str, timeout_seconds: float = 1.0) -> bool:
    """Return whether the configured Valkey endpoint answers PING."""
    try:
        from valkey import Valkey

        client = Valkey.from_url(
            url,
            socket_connect_timeout=timeout_seconds,
            socket_timeout=timeout_seconds,
            decode_responses=True,
        )
        try:
            return client.ping() is True
        finally:
            client.close()
    except Exception:
        return False


class CachePort(Protocol):
    def get(self, key: str) -> Any | None: ...

    def set(self, key: str, value: Any, ttl_seconds: int) -> None: ...


class InMemoryCache:
    """Local demonstration replacement; not a Valkey client."""

    def __init__(self) -> None:
        self._values: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        item = self._values.get(key)
        if item is None:
            return None
        expires_at, value = item
        if expires_at <= time.monotonic():
            del self._values[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        self._values[key] = (time.monotonic() + ttl_seconds, value)


class InMemoryRateLimiter:
    """Best-effort local stub. State is process-local and resettable."""

    def __init__(self) -> None:
        self._windows: dict[str, tuple[float, int]] = {}

    def allow(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        expires_at, count = self._windows.get(key, (now + window_seconds, 0))
        if now >= expires_at:
            expires_at, count = now + window_seconds, 0
        if count >= limit:
            self._windows[key] = (expires_at, count)
            return False, 0
        count += 1
        self._windows[key] = (expires_at, count)
        return True, max(0, limit - count)


class LocalSseStub:
    """Finite fixture stream for local contract development."""

    def events(self) -> list[dict]:
        return [
            {"event": "fixture", "data": {"sequence": 1, "kind": "demo"}},
            {"event": "fixture", "data": {"sequence": 2, "kind": "demo"}},
            {"event": "done", "data": {"status": "fixture-complete"}},
        ]

