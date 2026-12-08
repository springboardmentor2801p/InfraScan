"""Shared or single-process throttle for failed login attempts.

Configure AUTH_LOGIN_REDIS_URL in multi-worker deployments. When Redis is
configured but unavailable, login checks fail closed with 503; they never
silently fall back to per-worker counters.
"""
from collections import deque
from hashlib import sha256
from math import ceil
import os
from threading import Lock
from time import monotonic, time
from uuid import uuid4

from fastapi import HTTPException, Request, status


def _opaque_key(request: Request, email: str) -> str:
    ip = request.client.host if request.client else "unknown"
    return sha256(f"{email.strip().lower()}\0{ip}".encode("utf-8")).hexdigest()


class LoginAttemptLimiter:
    """Process-local sliding window for single-worker development/testing."""
    def __init__(self, max_failures: int = 8, window_seconds: int = 300):
        if max_failures < 1 or window_seconds < 1:
            raise ValueError("Login throttle limits must be positive")
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._failures: dict[str, deque[float]] = {}
        self._lock = Lock()

    def check(self, request: Request, email: str, *, now: float | None = None) -> str:
        key = _opaque_key(request, email)
        current = monotonic() if now is None else now
        with self._lock:
            self._prune(current)
            failures = self._failures.get(key)
            if failures and len(failures) >= self.max_failures:
                retry_after = max(1, ceil(self.window_seconds - (current - failures[0])))
                raise _throttled(retry_after)
        return key

    def failed(self, key: str, *, now: float | None = None) -> None:
        current = monotonic() if now is None else now
        with self._lock:
            self._prune(current)
            self._failures.setdefault(key, deque()).append(current)

    def succeeded(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)

    def _prune(self, now: float) -> None:
        expired = []
        for key, attempts in self._failures.items():
            while attempts and now - attempts[0] >= self.window_seconds:
                attempts.popleft()
            if not attempts:
                expired.append(key)
        for key in expired:
            del self._failures[key]


def _throttled(retry_after: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many unsuccessful login attempts. Try again later.",
        headers={"Retry-After": str(max(1, retry_after))},
    )


class RedisLoginAttemptLimiter:
    """Atomic account/IP sliding-window limiter backed by shared Redis ZSETs."""
    _CHECK_SCRIPT = """
    -- INFRASCAN_LOGIN_LIMIT_CHECK
    local key = KEYS[1]
    local now = tonumber(ARGV[1])
    local window = tonumber(ARGV[2])
    local limit = tonumber(ARGV[3])
    local member = ARGV[4]
    redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)
    local count = redis.call('ZCARD', key)
    if count >= limit then
      local first = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
      local retry = math.ceil(window - (now - tonumber(first[2])))
      return {0, math.max(1, retry)}
    end
    redis.call('ZADD', key, now, member)
    redis.call('PEXPIRE', key, window * 1000)
    return {1, 0}
    """
    _CLEAR_SCRIPT = """
    -- INFRASCAN_LOGIN_LIMIT_CLEAR
    return redis.call('DEL', KEYS[1])
    """

    def __init__(self, client, max_failures: int = 8, window_seconds: int = 300, prefix: str = "infrascan:auth:login"):
        if max_failures < 1 or window_seconds < 1:
            raise ValueError("Login throttle limits must be positive")
        self.client = client
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self.prefix = prefix

    def _redis_key(self, request: Request, email: str) -> str:
        return f"{self.prefix}:{_opaque_key(request, email)}"

    def check(self, request: Request, email: str) -> str:
        key = self._redis_key(request, email)
        try:
            allowed, retry_after = self.client.eval(
                self._CHECK_SCRIPT, 1, key, time(), self.window_seconds,
                self.max_failures, uuid4().hex,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Login protection is temporarily unavailable. Try again later.",
                headers={"Retry-After": "30"},
            ) from exc
        if not int(allowed):
            raise _throttled(int(retry_after))
        return key

    def failed(self, key: str) -> None:
        # check() atomically reserves each attempt before password verification.
        # Keeping the interface aligned with the local limiter simplifies the
        # route and ensures concurrent worker requests cannot exceed the limit.
        return None

    def succeeded(self, key: str) -> None:
        try:
            self.client.eval(self._CLEAR_SCRIPT, 1, key)
        except Exception as exc:
            # Authentication succeeded, but we must not claim the throttle was
            # reset if the shared store is unavailable.
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Login protection is temporarily unavailable. Try again later.",
                headers={"Retry-After": "30"},
            ) from exc


def _build_limiter():
    max_failures = int(os.getenv("AUTH_LOGIN_MAX_FAILURES", "8"))
    window_seconds = int(os.getenv("AUTH_LOGIN_WINDOW_SECONDS", "300"))
    redis_url = os.getenv("AUTH_LOGIN_REDIS_URL")
    if redis_url:
        try:
            from redis import Redis
        except ImportError as exc:
            raise RuntimeError("AUTH_LOGIN_REDIS_URL is set but the redis package is not installed") from exc
        client = Redis.from_url(redis_url, socket_connect_timeout=2, socket_timeout=2, health_check_interval=30)
        return RedisLoginAttemptLimiter(client, max_failures, window_seconds)
    return LoginAttemptLimiter(max_failures, window_seconds)


login_attempt_limiter = _build_limiter()
