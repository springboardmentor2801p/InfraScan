"""Login throttling regression tests using an isolated in-memory SQLite DB."""
from pathlib import Path
import sys
import unittest
import os
from threading import Lock
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import auth_routes
import main
from auth_utils import hash_password
from database import Base
from login_rate_limit import RedisLoginAttemptLimiter
from user_models import User


class LoginRateLimitTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
        self.email = f"rate-limit-{uuid4().hex}@example.invalid"
        self.password = "test-only-password-not-a-real-secret"
        with self.Session() as db:
            db.add(User(name="Rate Limit Test", email=self.email,
                        hashed_password=hash_password(self.password),
                        role="Infrastructure Inspector", is_active=True))
            db.commit()

        def db_override():
            session = self.Session()
            try:
                yield session
            finally:
                session.close()

        self.app = main.app
        self.app.dependency_overrides[auth_routes.get_db] = db_override
        self.client = TestClient(self.app, client=("198.51.100.11", 5000))
        self.other_ip_client = TestClient(self.app, client=("198.51.100.12", 5000))

    def tearDown(self):
        self.app.dependency_overrides.clear()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def login(self, client, password):
        return client.post("/auth/login", data={"username": self.email, "password": password})

    def test_failed_attempts_throttle_only_account_ip_pair_and_success_resets_counter(self):
        for _ in range(4):
            self.assertEqual(self.login(self.client, "incorrect-test-value").status_code, 401)

        # A valid login from another client is not locked by failures elsewhere.
        self.assertEqual(self.login(self.other_ip_client, self.password).status_code, 200)
        # A correct password clears this exact client/account counter.
        self.assertEqual(self.login(self.client, self.password).status_code, 200)

        for _ in range(8):
            self.assertEqual(self.login(self.client, "incorrect-test-value").status_code, 401)
        throttled = self.login(self.client, "incorrect-test-value")
        self.assertEqual(throttled.status_code, 429)
        self.assertGreaterEqual(int(throttled.headers["retry-after"]), 1)
        self.assertLessEqual(int(throttled.headers["retry-after"]), 300)
        self.assertEqual(self.login(self.other_ip_client, self.password).status_code, 200)


class SharedRedisRateLimitTests(unittest.TestCase):
    class FakeRedis:
        """Small atomic-eval stand-in shared by simulated worker instances."""
        def __init__(self):
            self.rows = {}
            self.lock = Lock()
            self.fail = False

        def eval(self, script, numkeys, key, *args):
            if self.fail:
                raise ConnectionError("controlled Redis outage")
            with self.lock:
                if "INFRASCAN_LOGIN_LIMIT_CLEAR" in script:
                    self.rows.pop(key, None)
                    return 1
                now, window, limit, member = float(args[0]), int(args[1]), int(args[2]), args[3]
                entries = [(score, value) for score, value in self.rows.get(key, []) if score > now - window]
                if len(entries) >= limit:
                    return [0, max(1, int(window - (now - entries[0][0]) + 0.999999))]
                entries.append((now, member))
                self.rows[key] = entries
                return [1, 0]

    def setUp(self):
        self.redis = self.FakeRedis()
        self.worker_a = RedisLoginAttemptLimiter(self.redis, max_failures=2, window_seconds=300)
        self.worker_b = RedisLoginAttemptLimiter(self.redis, max_failures=2, window_seconds=300)
        self.client_a = TestClient(main.app, client=("198.51.100.31", 5000))
        self.client_b = TestClient(main.app, client=("198.51.100.31", 5000))

    def tearDown(self):
        self.client_a.close()
        self.client_b.close()

    def test_multiple_workers_share_counter_success_clears_and_client_isolation(self):
        # TestClient exposes ASGI requests; use the underlying synthetic request
        # in order to exercise the same key generation without a live service.
        from starlette.requests import Request

        def request(ip):
            return Request({"type": "http", "client": (ip, 5000), "headers": [], "method": "POST", "scheme": "http", "path": "/auth/login", "query_string": b"", "server": ("test", 80), "http_version": "1.1", "root_path": ""})

        req1, req2 = request("198.51.100.31"), request("198.51.100.31")
        key = self.worker_a.check(req1, "person@example.invalid"); self.worker_a.failed(key)
        key = self.worker_b.check(req2, "person@example.invalid"); self.worker_b.failed(key)
        with self.assertRaises(Exception) as throttled:
            self.worker_a.check(req1, "person@example.invalid")
        self.assertEqual(getattr(throttled.exception, "status_code", None), 429)
        # A different client IP has an independent bucket.
        other_key = self.worker_b.check(request("198.51.100.32"), "person@example.invalid")
        self.worker_b.succeeded(other_key)
        # A valid login clears the shared counter seen by the other worker.
        self.worker_b.succeeded(self.worker_b._redis_key(req2, "person@example.invalid"))
        self.worker_a.check(req1, "person@example.invalid")

    def test_shared_store_failure_fails_closed(self):
        from starlette.requests import Request
        req = Request({"type": "http", "client": ("198.51.100.41", 5000), "headers": [], "method": "POST", "scheme": "http", "path": "/auth/login", "query_string": b"", "server": ("test", 80), "http_version": "1.1", "root_path": ""})
        self.redis.fail = True
        with self.assertRaises(Exception) as unavailable:
            self.worker_a.check(req, "person@example.invalid")
        self.assertEqual(getattr(unavailable.exception, "status_code", None), 503)

    def test_shared_store_recovers_after_a_temporary_outage(self):
        from starlette.requests import Request
        req = Request({"type": "http", "client": ("198.51.100.42", 5000), "headers": [], "method": "POST", "scheme": "http", "path": "/auth/login", "query_string": b"", "server": ("test", 80), "http_version": "1.1", "root_path": ""})
        self.redis.fail = True
        with self.assertRaises(Exception) as unavailable:
            self.worker_a.check(req, "person@example.invalid")
        self.assertEqual(getattr(unavailable.exception, "status_code", None), 503)
        self.redis.fail = False
        key = self.worker_a.check(req, "person@example.invalid")
        self.worker_a.succeeded(key)
        self.assertEqual(self.worker_b.check(req, "person@example.invalid"), key)


@unittest.skipUnless(os.getenv("AUTH_LOGIN_REDIS_TEST_URL"), "set AUTH_LOGIN_REDIS_TEST_URL to run against an isolated Redis validation instance")
class RedisServerIntegrationTests(unittest.TestCase):
    """Opt-in integration checks; use a dedicated, non-production Redis DB."""
    def setUp(self):
        from redis import Redis
        self.prefix = f"infrascan:test:{uuid4().hex}"
        url = os.environ["AUTH_LOGIN_REDIS_TEST_URL"]
        self.client_a = Redis.from_url(url, socket_connect_timeout=2, socket_timeout=2)
        self.client_b = Redis.from_url(url, socket_connect_timeout=2, socket_timeout=2)
        self.worker_a = RedisLoginAttemptLimiter(self.client_a, max_failures=2, window_seconds=300, prefix=self.prefix)
        self.worker_b = RedisLoginAttemptLimiter(self.client_b, max_failures=2, window_seconds=300, prefix=self.prefix)

    def tearDown(self):
        for client in (self.client_a, self.client_b):
            for key in client.scan_iter(match=f"{self.prefix}:*"):
                client.delete(key)
            client.close()

    def test_separate_worker_clients_share_limit_reset_and_client_isolation(self):
        from fastapi import HTTPException
        from starlette.requests import Request

        def request(ip):
            return Request({"type": "http", "client": (ip, 5000), "headers": [], "method": "POST", "scheme": "http", "path": "/auth/login", "query_string": b"", "server": ("test", 80), "http_version": "1.1", "root_path": ""})

        first, second = request("198.51.100.51"), request("198.51.100.51")
        key = self.worker_a.check(first, "person@example.invalid")
        self.worker_a.failed(key)
        self.worker_b.failed(self.worker_b.check(second, "person@example.invalid"))
        with self.assertRaises(HTTPException) as throttled:
            self.worker_a.check(first, "person@example.invalid")
        self.assertEqual(throttled.exception.status_code, 429)
        self.assertGreaterEqual(int(throttled.exception.headers["Retry-After"]), 1)

        other_key = self.worker_b.check(request("198.51.100.52"), "person@example.invalid")
        self.worker_b.succeeded(other_key)
        self.worker_b.succeeded(self.worker_b._redis_key(second, "person@example.invalid"))
        self.worker_a.check(first, "person@example.invalid")


if __name__ == "__main__":
    unittest.main()
