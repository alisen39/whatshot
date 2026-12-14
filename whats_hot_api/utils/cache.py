from __future__ import annotations

import asyncio
import base64
from collections import OrderedDict
from dataclasses import dataclass
from datetime import UTC, datetime
from time import monotonic
from typing import Any

import orjson

from whats_hot_api.config import config
from whats_hot_api.utils.logger import logger

try:
    import redis.asyncio as aioredis
except ImportError:
    aioredis = None  # type: ignore[assignment]


class CacheData:
    __slots__ = ("update_time", "data", "from_redis")

    def __init__(self, update_time: str, data: Any, *, from_redis: bool = False):
        self.from_redis = from_redis
        self.update_time = update_time
        self.data = data


@dataclass(slots=True)
class _MemoryEntry:
    value: CacheData
    expires_at: float


class DualCache:
    _max_memory_size = 100
    _redis_retry_seconds = 30

    def __init__(self) -> None:
        self._memory: OrderedDict[str, _MemoryEntry] = OrderedDict()
        self._redis: aioredis.Redis | None = None  # type: ignore[name-defined]
        self._probing: asyncio.Event | None = None
        self._redis_available = False
        self._redis_tried = False
        # After a failed ping, the next attempt waits until this monotonic time; inf = no retry.
        self._redis_retry_at = float("inf")

    def _resolve_ttl(self, ttl: int | None) -> int:
        return config.CACHE_TTL if ttl is None else ttl

    def _purge_expired_memory(self) -> None:
        now = monotonic()
        expired_keys = [
            key for key, entry in self._memory.items() if entry.expires_at <= now
        ]
        for key in expired_keys:
            self._memory.pop(key, None)

    def _get_memory(self, key: str) -> CacheData | None:
        entry = self._memory.get(key)
        if entry is None:
            return None
        if entry.expires_at <= monotonic():
            self._memory.pop(key, None)
            return None
        self._memory.move_to_end(key)
        return entry.value

    def _set_memory(self, key: str, value: CacheData, ttl: int) -> None:
        if ttl <= 0:
            self._memory.pop(key, None)
            return
        self._purge_expired_memory()
        self._memory[key] = _MemoryEntry(
            value=CacheData(value.update_time, value.data) if value.from_redis else value,
            expires_at=monotonic() + ttl,
        )
        self._memory.move_to_end(key)
        while len(self._memory) > self._max_memory_size:
            self._memory.popitem(last=False)

    async def _ensure_redis(self, *, wait_for_probe: bool = False) -> None:
        # Reads may use local data during a probe. Latest writers must not
        # silently skip Redis just because another writer is connecting.
        while wait_for_probe and self._probing is not None:
            await self._probing.wait()
        if self._redis_tried and monotonic() < self._redis_retry_at:
            return
        self._redis_tried = True
        self._redis_retry_at = float("inf")
        if aioredis is None:
            return
        if not config.REDIS_HOST:
            return
        self._probing = asyncio.Event()
        try:
            if self._redis is None:
                self._redis = aioredis.Redis(
                    host=config.REDIS_HOST,
                    port=config.REDIS_PORT,
                    password=config.REDIS_PASSWORD or None,
                    db=config.REDIS_DB,
                    decode_responses=False,
                )
            await asyncio.wait_for(self._redis.ping(), timeout=2)
            self._redis_available = True
            logger.info("📦 [Redis] connected successfully.")
        except asyncio.CancelledError:
            # A cancelled probe must not leave the in-progress sentinel set.
            self._redis_available = False
            self._redis_tried = False
            raise
        except Exception as e:
            self._redis_available = False
            self._redis_retry_at = monotonic() + self._redis_retry_seconds
            logger.error(f"📦 [Redis] connection failed: {e}")
        finally:
            self._probing.set()
            self._probing = None

    async def get(self, key: str) -> CacheData | None:
        await self._ensure_redis()
        if self._redis_available and self._redis:
            try:
                raw = await self._redis.get(key)
                if raw:
                    obj = orjson.loads(raw)
                    if "dataBase64" in obj:
                        # Raw response bodies (response_type="arraybuffer").
                        return CacheData(
                            update_time=obj["updateTime"],
                            data=base64.b64decode(obj["dataBase64"]),
                            from_redis=True,
                        )
                    return CacheData(update_time=obj["updateTime"], data=obj["data"], from_redis=True)
            except Exception as e:
                logger.error(f"📦 [Redis] get error: {e}")
        return self._get_memory(key)

    async def set(self, key: str, value: CacheData, ttl: int | None = None) -> None:
        ttl_seconds = self._resolve_ttl(ttl)
        await self._ensure_redis()
        if self._redis_available and self._redis:
            try:
                if isinstance(value.data, bytes):
                    payload = {
                        "updateTime": value.update_time,
                        "dataBase64": base64.b64encode(value.data).decode("ascii"),
                    }
                else:
                    payload = {"updateTime": value.update_time, "data": value.data}
                raw = orjson.dumps(payload)
                if ttl_seconds > 0:
                    await self._redis.set(key, raw, ex=ttl_seconds)
                else:
                    await self._redis.delete(key)
                logger.info(f"💾 [REDIS] {key} has been cached")
            except Exception as e:
                logger.error(f"📦 [Redis] set error: {e}")
        self._set_memory(key, value, ttl_seconds)
        logger.info(f"💾 [NodeCache] {key} has been cached")

    async def set_latest(self, key: str, value: CacheData, ttl: int) -> None:
        """Publish JSON snapshots in observation order across processes and the LRU."""
        def timestamp(raw: str) -> datetime:
            dt = datetime.fromisoformat(raw)
            return dt if dt.tzinfo else dt.replace(tzinfo=UTC)

        observed = timestamp(value.update_time)

        def newer(raw: str) -> bool:
            try:
                return timestamp(raw) > observed
            except (ValueError, TypeError):
                return False

        await self._ensure_redis(wait_for_probe=True)
        if self._redis_available and self._redis:
            try:
                payload = orjson.dumps({"updateTime": value.update_time, "data": value.data})

                async def publish(pipe: Any) -> bool:
                    previous = await pipe.get(key)
                    if previous:
                        try:
                            stored = orjson.loads(previous)
                        except orjson.JSONDecodeError:
                            stored = None
                        if isinstance(stored, dict) and newer(stored.get("updateTime")):
                            return False
                    pipe.multi()
                    pipe.set(key, payload, ex=ttl)
                    return True

                # Redis retries WATCH conflicts with a new read. Limit elapsed
                # time, not the number of writers allowed to win a race.
                async with asyncio.timeout(2):
                    if not await self._redis.transaction(publish, key, value_from_callable=True):
                        return
                logger.info(f"💾 [REDIS] {key} has been cached")
            except Exception as exc:
                logger.error(f"📦 [Redis] latest snapshot write failed: {exc}")
        local = self._get_memory(key)
        if local is None or not newer(local.update_time):
            self._set_memory(key, value, ttl)

    async def delete(self, key: str) -> None:
        await self._ensure_redis()
        if self._redis_available and self._redis:
            try:
                await self._redis.delete(key)
                logger.info(f"🗑️ [REDIS] {key} has been deleted from Redis")
            except Exception as e:
                logger.error(f"📦 [Redis] del error: {e}")
        self._memory.pop(key, None)
        logger.info(f"🗑️ [CACHE] {key} has been deleted from NodeCache")

    async def close(self) -> None:
        redis_client = self._redis
        self._redis = None
        self._redis_available = False
        self._redis_tried = False
        if redis_client:
            try:
                await redis_client.aclose()
            except RuntimeError as exc:
                if "Event loop is closed" not in str(exc):
                    raise
                logger.warning("⚠️ Redis client was bound to a closed event loop; discarded")
            except Exception as exc:
                logger.warning(f"⚠️ Redis close failed: {exc}")
        self._memory.clear()


cache = DualCache()
