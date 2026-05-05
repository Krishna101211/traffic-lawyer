import json
import time
from typing import Optional, Tuple
from dataclasses import dataclass, field
from .config import config
from .utils import generate_cache_key, logger


@dataclass
class CacheEntry:
    query: str
    answer: str
    question_type: str
    token_usage: dict
    created_at: float = field(default_factory=time.time)
    hit_count: int = 0

    def to_dict(self) -> dict:
        return {
            "query": self.query,
            "answer": self.answer,
            "question_type": self.question_type,
            "token_usage": self.token_usage,
            "created_at": self.created_at,
            "hit_count": self.hit_count,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CacheEntry":
        return cls(
            query=data["query"],
            answer=data["answer"],
            question_type=data["question_type"],
            token_usage=data["token_usage"],
            created_at=data.get("created_at", time.time()),
            hit_count=data.get("hit_count", 0),
        )


class _RedisCacheBackend:
    def __init__(self, url: str, ttl: int):
        self._client = None
        self._url = url
        self._ttl = ttl

    def _get_client(self):
        if self._client is None:
            try:
                import redis

                self._client = redis.from_url(self._url, decode_responses=True)
                self._client.ping()
                logger.info(f"Cache Redis connected at {self._url}")
            except Exception as e:
                logger.warning(f"Cache Redis unavailable ({e}), using local fallback")
                self._client = None
        return self._client

    def get(self, key: str) -> Optional[CacheEntry]:
        client = self._get_client()
        if client is None:
            return None
        try:
            raw = client.get(f"cache:{key}")
            if raw:
                return CacheEntry.from_dict(json.loads(raw))
        except Exception as e:
            logger.warning(f"Cache Redis get failed: {e}")
        return None

    def set(self, key: str, entry: CacheEntry):
        client = self._get_client()
        if client is None:
            return
        try:
            client.setex(
                f"cache:{key}",
                self._ttl,
                json.dumps(entry.to_dict()),
            )
        except Exception as e:
            logger.warning(f"Cache Redis set failed: {e}")

    def delete(self, key: str):
        client = self._get_client()
        if client is None:
            return
        try:
            client.delete(f"cache:{key}")
        except Exception as e:
            logger.warning(f"Cache Redis delete failed: {e}")

    def clear(self):
        client = self._get_client()
        if client is None:
            return
        try:
            for key in client.scan_iter("cache:*"):
                client.delete(key)
        except Exception as e:
            logger.warning(f"Cache Redis clear failed: {e}")

    def is_available(self) -> bool:
        return self._get_client() is not None


class SemanticCache:
    def __init__(self):
        self._local: dict[str, CacheEntry] = {}
        self._enabled = config.cache.enabled
        self._ttl = config.cache.ttl_seconds
        self._max_entries = config.cache.max_entries
        if config.cache.backend == "redis":
            self._redis = _RedisCacheBackend(config.cache.redis_url, self._ttl)
        else:
            self._redis = None

    def get(self, query: str) -> Optional[Tuple[str, str, dict]]:
        if not self._enabled:
            return None

        key = generate_cache_key(query)

        if self._redis and self._redis.is_available():
            entry = self._redis.get(key)
            if entry is not None:
                entry.hit_count += 1
                logger.info(
                    "Cache hit (Redis)",
                    extra={"query": query[:50], "hit_count": entry.hit_count},
                )
                return entry.answer, entry.question_type, entry.token_usage

        entry = self._local.get(key)
        if entry is None:
            return None

        if time.time() - entry.created_at > self._ttl:
            del self._local[key]
            return None

        entry.hit_count += 1
        logger.info(
            "Cache hit (local)",
            extra={"query": query[:50], "hit_count": entry.hit_count},
        )
        return entry.answer, entry.question_type, entry.token_usage

    def set(self, query: str, answer: str, question_type: str, token_usage: dict):
        if not self._enabled:
            return

        if len(self._local) >= self._max_entries:
            self._evict_oldest()

        key = generate_cache_key(query)
        entry = CacheEntry(
            query=query,
            answer=answer,
            question_type=question_type,
            token_usage=token_usage,
        )

        if self._redis and self._redis.is_available():
            self._redis.set(key, entry)

        self._local[key] = entry
        logger.debug("Cache set", extra={"query": query[:50]})

    def _evict_oldest(self):
        if not self._local:
            return
        oldest_key = min(self._local, key=lambda k: self._local[k].created_at)
        del self._local[oldest_key]
        logger.debug("Cache evicted oldest entry")

    def clear(self):
        self._local.clear()
        if self._redis and self._redis.is_available():
            self._redis.clear()
        logger.info("Cache cleared")

    @property
    def size(self) -> int:
        return len(self._local)


cache = SemanticCache()
