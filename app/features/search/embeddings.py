from __future__ import annotations

import hashlib
import json
import logging
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)

# In-process LRU for identical strings (per process)
_EMBED_DIM = 768

try:
    import redis

    _redis_client: Any = None

    def _get_redis():
        global _redis_client
        if _redis_client is not None:
            return _redis_client if _redis_client else None
        url = __import__("os").getenv("ATS_REDIS_URL", "").strip()
        if not url:
            _redis_client = False
            return None
        try:
            _redis_client = redis.from_url(url, decode_responses=True)
            _redis_client.ping()
        except Exception as exc:
            logger.warning("Redis unavailable for embedding cache: %s", exc)
            _redis_client = False
        return _redis_client if _redis_client else None
except ImportError:
    def _get_redis():
        return None


def _redis_cache_get(key: str) -> list[float] | None:
    r = _get_redis()
    if not r or r is False:
        return None
    try:
        raw = r.get(key)
        if not raw:
            return None
        return json.loads(raw)
    except Exception:
        return None


def _redis_cache_set(key: str, vec: list[float], ttl: int = 3600) -> None:
    r = _get_redis()
    if not r or r is False:
        return
    try:
        r.setex(key, ttl, json.dumps(vec))
    except Exception:
        pass


def _embedding_cache_key(text: str) -> str:
    h = hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()[:48]
    return f"ats:embed:{h}"


def embed_text(text: str) -> list[float]:
    """
    Gemini text-embedding-004 (768 dims). Returns empty list if no API key or failure.
    """
    t = (text or "").strip()
    if not t:
        return []

    key = _embedding_cache_key(t)
    cached = _redis_cache_get(key)
    if cached and len(cached) == _EMBED_DIM:
        return cached

    vec = _embed_text_uncached(t)
    if vec:
        _redis_cache_set(key, vec)
    return vec


def _embed_text_uncached(text: str) -> list[float]:
    key = settings.gemini_api_key.strip()
    if not key:
        return []

    from urllib import request as urlrequest

    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"text-embedding-004:embedContent?key={key}"
    )
    body = {"model": "models/text-embedding-004", "content": {"parts": [{"text": text[:8000]}]}}
    req = urlrequest.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlrequest.urlopen(req, timeout=settings.gemini_timeout_seconds) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        emb = (payload.get("embedding") or {}).get("values") or []
        out = [float(x) for x in emb]
        if len(out) != _EMBED_DIM:
            logger.warning("Unexpected embedding dim %s", len(out))
            return []
        return out
    except Exception as exc:
        logger.warning("Gemini embed failed: %s", exc)
        return []


def embedding_to_literal(vec: list[float] | None) -> str | None:
    if not vec:
        return None
    return "[" + ",".join(str(float(x)) for x in vec) + "]"


def parse_embedding_literal(s: str | None) -> list[float] | None:
    if not s or not str(s).strip():
        return None
    try:
        if str(s).strip().startswith("["):
            arr = json.loads(s)
        else:
            return None
        if isinstance(arr, list) and arr and isinstance(arr[0], (int, float)):
            return [float(x) for x in arr]
    except Exception:
        pass
    return None


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    import math

    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return max(-1.0, min(1.0, dot / (na * nb)))
