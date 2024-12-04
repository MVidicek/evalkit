"""Response caching for LLM calls — avoids redundant API calls."""

from __future__ import annotations

import hashlib
import json
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class Cache(ABC):
    """Abstract base class for response caches."""

    @abstractmethod
    def get(self, key: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def set(self, key: str, value: dict[str, Any], ttl: int | None = None) -> None: ...

    @abstractmethod
    def invalidate(self, key: str) -> bool: ...

    @abstractmethod
    def stats(self) -> dict[str, int]: ...

    @staticmethod
    def make_key(prompt_text: str, model: str, input_vars: dict[str, Any]) -> str:
        """Create a deterministic cache key from prompt + model + input."""
        payload = json.dumps(
            {"prompt": prompt_text, "model": model, "input": input_vars},
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


class FileCache(Cache):
    """File-system-based response cache.

    Stores cached responses as JSON files in a directory, keyed by a hash
    of (prompt, model, input). Supports optional TTL (time-to-live) in seconds.
    """

    def __init__(self, cache_dir: str = ".evalkit/cache") -> None:
        self._dir = Path(cache_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._hits = 0
        self._misses = 0

    def _path(self, key: str) -> Path:
        return self._dir / f"{key}.json"

    def get(self, key: str) -> dict[str, Any] | None:
        path = self._path(key)
        if not path.exists():
            self._misses += 1
            return None

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            self._misses += 1
            return None

        # Check TTL expiration
        if "expires_at" in data and data["expires_at"] is not None:
            if time.time() > data["expires_at"]:
                path.unlink(missing_ok=True)
                self._misses += 1
                return None

        self._hits += 1
        return data.get("value")

    def set(self, key: str, value: dict[str, Any], ttl: int | None = None) -> None:
        path = self._path(key)
        data = {
            "value": value,
            "created_at": time.time(),
            "expires_at": (time.time() + ttl) if ttl else None,
        }
        path.write_text(json.dumps(data, default=str), encoding="utf-8")

    def invalidate(self, key: str) -> bool:
        path = self._path(key)
        if path.exists():
            path.unlink()
            return True
        return False

    def clear(self) -> int:
        """Remove all cached entries. Returns the count of entries removed."""
        count = 0
        for f in self._dir.glob("*.json"):
            f.unlink()
            count += 1
        return count

    def stats(self) -> dict[str, int]:
        """Return cache hit/miss statistics and total entries on disk."""
        entry_count = sum(1 for _ in self._dir.glob("*.json"))
        return {
            "hits": self._hits,
            "misses": self._misses,
            "entries": entry_count,
        }


class RedisCache(Cache):
    """Redis-backed response cache for shared/distributed caching.

    Requires a running Redis instance and the ``redis`` Python package.
    """

    def __init__(
        self,
        url: str = "redis://localhost:6379",
        prefix: str = "evalkit:",
        default_ttl: int = 86400,
    ) -> None:
        self._prefix = prefix
        self._default_ttl = default_ttl
        self._hits = 0
        self._misses = 0
        try:
            import redis

            self._client = redis.from_url(url, decode_responses=True)
        except ImportError:
            raise ImportError(
                "The 'redis' package is required for RedisCache. "
                "Install it with: pip install redis"
            )

    def _make_redis_key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    def get(self, key: str) -> dict[str, Any] | None:
        raw = self._client.get(self._make_redis_key(key))
        if raw is None:
            self._misses += 1
            return None
        self._hits += 1
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    def set(self, key: str, value: dict[str, Any], ttl: int | None = None) -> None:
        ttl = ttl or self._default_ttl
        self._client.setex(
            self._make_redis_key(key),
            ttl,
            json.dumps(value, default=str),
        )

    def invalidate(self, key: str) -> bool:
        return bool(self._client.delete(self._make_redis_key(key)))

    def stats(self) -> dict[str, int]:
        keys = self._client.keys(f"{self._prefix}*")
        return {
            "hits": self._hits,
            "misses": self._misses,
            "entries": len(keys),
        }
