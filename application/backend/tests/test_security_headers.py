import unittest

from fastapi.testclient import TestClient

import main


class SecurityHeaderTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def tearDown(self):
        self.client.close()

    def test_api_responses_include_browser_security_headers(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(response.headers["x-frame-options"], "DENY")
        self.assertEqual(response.headers["referrer-policy"], "strict-origin-when-cross-origin")
        self.assertIn("frame-ancestors 'none'", response.headers["content-security-policy"])
        self.assertNotIn("strict-transport-security", response.headers)

    def test_documentation_html_is_not_given_an_incompatible_api_csp(self):
        response = self.client.get("/docs")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("content-security-policy", response.headers)

    def test_allowed_cors_origin_is_explicit_and_credentials_are_enabled(self):
        response = self.client.options("/auth/login", headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("access-control-allow-origin"), "http://localhost:5173")
        self.assertEqual(response.headers.get("access-control-allow-credentials"), "true")

    def test_disallowed_cors_origin_gets_no_allow_origin_header(self):
        response = self.client.options("/auth/login", headers={
            "Origin": "https://invalid-origin.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        })
        self.assertNotEqual(response.headers.get("access-control-allow-origin"), "https://invalid-origin.example")
        self.assertNotEqual(response.headers.get("access-control-allow-origin"), "*")

    def test_cors_allows_required_headers_and_rejects_unneeded_methods_or_headers(self):
        allowed = self.client.options("/auth/login", headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "authorization,content-type",
        })
        self.assertEqual(allowed.status_code, 200)
        self.assertIn("PATCH", allowed.headers.get("access-control-allow-methods", ""))

        disallowed_method = self.client.options("/auth/login", headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "TRACE",
        })
        self.assertEqual(disallowed_method.status_code, 400)

        disallowed_header = self.client.options("/auth/login", headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "x-unneeded-header",
        })
        self.assertEqual(disallowed_header.status_code, 400)
