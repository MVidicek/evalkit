"""Tests for file-based response cache."""

import json
import time

import pytest

from evalkit.cache import FileCache


class TestFileCache:
    @pytest.fixture
    def cache(self, tmp_path):
        return FileCache(str(tmp_path / "cache"))

    def test_get_miss(self, cache):
        result = cache.get("nonexistent")
        assert result is None

    def test_set_and_get(self, cache):
        cache.set("key1", {"text": "hello", "latency_ms": 100})
        result = cache.get("key1")
        assert result is not None
        assert result["text"] == "hello"
        assert result["latency_ms"] == 100

    def test_invalidate(self, cache):
        cache.set("key1", {"text": "hello"})
        assert cache.get("key1") is not None

        removed = cache.invalidate("key1")
        assert removed is True
        assert cache.get("key1") is None

    def test_invalidate_nonexistent(self, cache):
        removed = cache.invalidate("nonexistent")
        assert removed is False

    def test_clear(self, cache):
        cache.set("key1", {"text": "a"})
        cache.set("key2", {"text": "b"})
        count = cache.clear()
        assert count == 2
        assert cache.get("key1") is None
        assert cache.get("key2") is None

    def test_stats(self, cache):
        cache.set("key1", {"text": "hello"})
        cache.get("key1")  # hit
        cache.get("key2")  # miss

        stats = cache.stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["entries"] == 1

    def test_ttl_expiration(self, cache):
        cache.set("key1", {"text": "hello"}, ttl=1)
        assert cache.get("key1") is not None

        # Manually expire by manipulating the file
        path = cache._path("key1")
        data = json.loads(path.read_text())
        data["expires_at"] = time.time() - 10  # Expired 10 seconds ago
        path.write_text(json.dumps(data))

        assert cache.get("key1") is None

    def test_make_key_deterministic(self, cache):
        key1 = cache.make_key("hello", "gpt-4o", {"text": "world"})
        key2 = cache.make_key("hello", "gpt-4o", {"text": "world"})
        assert key1 == key2

    def test_make_key_different_inputs(self, cache):
        key1 = cache.make_key("hello", "gpt-4o", {"text": "a"})
        key2 = cache.make_key("hello", "gpt-4o", {"text": "b"})
        assert key1 != key2

    def test_make_key_different_models(self, cache):
        key1 = cache.make_key("hello", "gpt-4o", {"text": "a"})
        key2 = cache.make_key("hello", "gpt-4o-mini", {"text": "a"})
        assert key1 != key2
