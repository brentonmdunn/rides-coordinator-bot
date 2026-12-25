"""Cache backend abstraction for pluggable storage (in-memory or Redis)."""

import logging
import pickle
import time
from collections import OrderedDict
from typing import Any, Protocol

logger = logging.getLogger(__name__)


class CacheBackend(Protocol):
    """Protocol that all cache backends must implement."""

    async def get(self, namespace: str, key: str) -> tuple[bool, Any]:
        """
        Retrieve a value from the cache.

        Args:
            namespace: Cache namespace.
            key: Serialised cache key.

        Returns:
            (hit, value) — hit is True when a non-expired entry was found.
        """
        ...

    async def set(self, namespace: str, key: str, value: Any, ttl: int | float | None) -> None:
        """
        Store a value in the cache.

        Args:
            namespace: Cache namespace.
            key: Serialised cache key.
            value: The object to cache.
            ttl: Time-to-live in seconds, or None for no expiry.
        """
        ...

    async def delete(self, namespace: str, key: str) -> None:
        """
        Remove a single entry from the cache.

        Args:
            namespace: Cache namespace.
            key: Serialised cache key.
        """
        ...

    async def clear_namespace(self, namespace: str) -> int:
        """
        Delete every entry in *namespace*.

        Returns:
            Number of entries removed.
        """
        ...

    async def clear_all(self) -> int:
        """
        Delete every entry across all namespaces.

        Returns:
            Number of entries removed.
        """
        ...


# ---------------------------------------------------------------------------
# In-memory backend (default)
# ---------------------------------------------------------------------------


class InMemoryBackend:
    """OrderedDict-backed LRU cache with a global entry limit."""

    def __init__(self, maxsize: int = 1024) -> None:
        self._maxsize = maxsize
        self._entries: OrderedDict[tuple[str, str], tuple[Any, float, float | None]] = OrderedDict()
        self._next_cleanup = 0.0

    def _purge_expired(self, now: float) -> None:
        if now < self._next_cleanup:
            return
        self._next_cleanup = now + 60
        expired = [
            key
            for key, (_, timestamp, ttl) in self._entries.items()
            if ttl is not None and now - timestamp > ttl
        ]
        for key in expired:
            del self._entries[key]

    async def get(self, namespace: str, key: str) -> tuple[bool, Any]:
        """Return (hit, value) for the given key, evicting expired entries."""
        now = time.monotonic()
        self._purge_expired(now)
        entry_key = (namespace, key)
        if entry_key not in self._entries:
            return False, None
        value, timestamp, ttl = self._entries[entry_key]
        if ttl is not None and now - timestamp > ttl:
            del self._entries[entry_key]
            return False, None
        self._entries.move_to_end(entry_key)
        return True, value

    async def set(self, namespace: str, key: str, value: Any, ttl: int | float | None) -> None:
        """Store a value under the shared LRU budget."""
        now = time.monotonic()
        self._purge_expired(now)
        entry_key = (namespace, key)
        self._entries[entry_key] = (value, now, ttl)
        self._entries.move_to_end(entry_key)
        while len(self._entries) > max(0, self._maxsize):
            self._entries.popitem(last=False)

    async def delete(self, namespace: str, key: str) -> None:
        """Remove key from the given namespace if it exists."""
        self._entries.pop((namespace, key), None)

    async def clear_namespace(self, namespace: str) -> int:
        """Clear all entries in namespace and return the count removed."""
        keys = [key for key in self._entries if key[0] == namespace]
        for key in keys:
            del self._entries[key]
        return len(keys)

    async def clear_all(self) -> int:
        """Clear every entry across all namespaces and return the total count removed."""
        total = len(self._entries)
        self._entries.clear()
        return total


# ---------------------------------------------------------------------------
# Redis backend (production)
# ---------------------------------------------------------------------------


class RedisBackend:
    """Redis-backed cache using ``redis.asyncio``."""

    # All keys are prefixed so they don't collide with other Redis users.
    _KEY_PREFIX = "cache"

    def __init__(self, url: str = "redis://localhost:6379") -> None:
        import redis.asyncio as aioredis

        self._redis = aioredis.from_url(url, decode_responses=False)
        logger.info(f"RedisBackend initialised (url={url})")

    def _make_key(self, namespace: str, key: str) -> str:
        return f"{self._KEY_PREFIX}:{namespace}:{key}"

    def _ns_pattern(self, namespace: str) -> str:
        return f"{self._KEY_PREFIX}:{namespace}:*"

    async def get(self, namespace: str, key: str) -> tuple[bool, Any]:
        """Return (hit, value) for the given key from Redis."""
        raw = await self._redis.get(self._make_key(namespace, key))
        if raw is None:
            return False, None
        return True, pickle.loads(raw)

    async def set(self, namespace: str, key: str, value: Any, ttl: int | float | None) -> None:
        """Pickle and store value in Redis, with optional TTL."""
        data = pickle.dumps(value)
        rkey = self._make_key(namespace, key)
        if ttl is not None:
            await self._redis.setex(rkey, int(ttl), data)
        else:
            await self._redis.set(rkey, data)

    async def delete(self, namespace: str, key: str) -> None:
        """Delete a single key from Redis."""
        await self._redis.delete(self._make_key(namespace, key))

    async def clear_namespace(self, namespace: str) -> int:
        """Delete all Redis keys matching the namespace prefix and return count."""
        return await self._clear_pattern(self._ns_pattern(namespace))

    async def clear_all(self) -> int:
        """Delete all cache keys from Redis and return total count removed."""
        return await self._clear_pattern(f"{self._KEY_PREFIX}:*")

    async def _clear_pattern(self, pattern: str) -> int:
        keys: list[bytes] = []
        deleted = 0
        async for key in self._redis.scan_iter(match=pattern):
            keys.append(key)
            if len(keys) >= 256:
                deleted += await self._redis.delete(*keys)
                keys.clear()
        if keys:
            deleted += await self._redis.delete(*keys)
        return deleted


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_backend: CacheBackend = InMemoryBackend()


def get_backend() -> CacheBackend:
    """Return the active cache backend."""
    return _backend


def set_backend(backend: CacheBackend) -> None:
    """Swap the cache backend.  Call once at startup."""
    global _backend
    _backend = backend
    logger.info(f"Cache backend set to {type(backend).__name__}")
