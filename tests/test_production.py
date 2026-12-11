"""Tests for Stage 9 production HTTP server, /health probe, and security middleware."""

import os
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from app.http_server import create_http_app
from app.server import mcp
from scripts.seed_database import ensure_database_initialized


class TestProductionHTTPServer(unittest.TestCase):
    """Verify /health, Origin validation, and Bearer auth in Streamable HTTP mode."""

    @classmethod
    def setUpClass(cls) -> None:
        ensure_database_initialized()

    def test_health_endpoint(self) -> None:
        app = create_http_app(mcp, host="127.0.0.1", stateless_http=True)
        with TestClient(app) as client:
            resp = client.get("/health")
            self.assertEqual(resp.status_code, 200)
            payload = resp.json()
            self.assertEqual(payload["status"], "ok")
            self.assertTrue(payload["database_ready"])

    def test_origin_validation_blocks_untrusted_origin(self) -> None:
        app = create_http_app(mcp, host="127.0.0.1", stateless_http=True)
        with TestClient(app) as client:
            resp = client.get("/health", headers={"Origin": "https://evil.example.com"})
            self.assertEqual(resp.status_code, 403)

    def test_http_bearer_auth_enforcement(self) -> None:
        app = create_http_app(mcp, host="127.0.0.1", stateless_http=True)
        with patch.dict(
            os.environ,
            {
                "REQUIRE_HTTP_AUTH": "true",
                "COFFEE_MANAGER_KEY": "prod-secret",
            },
        ):
            with TestClient(app) as client:
                # /health remains accessible for load-balancer/Docker probes
                health = client.get("/health")
                self.assertEqual(health.status_code, 200)

                # /mcp without Bearer token is rejected with 401
                unauth = client.post("/mcp", json={})
                self.assertEqual(unauth.status_code, 401)


if __name__ == "__main__":
    unittest.main()
