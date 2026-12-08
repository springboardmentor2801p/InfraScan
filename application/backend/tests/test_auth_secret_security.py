import unittest
from unittest.mock import patch

import jwt
from fastapi import HTTPException

import auth_dependencies
import auth_utils


class JwtSecretSecurityTests(unittest.TestCase):
    def test_signing_rejects_a_key_shorter_than_256_bits(self):
        with patch.object(auth_utils, "JWT_SECRET_KEY", "short-test-key"):
            with self.assertRaisesRegex(RuntimeError, "at least 32 UTF-8 bytes"):
                auth_utils.create_access_token(17, "Infrastructure Inspector")

    def test_signing_accepts_a_32_byte_key(self):
        secret = "x" * 32
        with patch.object(auth_utils, "JWT_SECRET_KEY", secret):
            token = auth_utils.create_access_token(17, "Infrastructure Inspector")
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        self.assertEqual(payload["sub"], "17")
        self.assertEqual(payload["role"], "Infrastructure Inspector")

    def test_authentication_rejects_weak_config_before_decoding(self):
        with patch.object(auth_dependencies, "JWT_SECRET_KEY", "short-test-key"):
            with self.assertRaises(HTTPException) as raised:
                auth_dependencies.get_current_user(token="untrusted", db=None)
        self.assertEqual(raised.exception.status_code, 500)
        self.assertEqual(raised.exception.detail, "JWT signing secret is not securely configured")
