"""Tests for Stage 8 authentication, RBAC, origin validation, and human approval."""

import os
import sys
import unittest
from unittest.mock import patch

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.mcpserver.exceptions import ToolError

from app.security.authorization import (
    AuthorizationError,
    Role,
    authenticate_token,
    authorize_tool,
    require_human_approval,
    validate_bearer_header,
    validate_origin,
)
from scripts.seed_database import seed_database


class TestSecurityUnit(unittest.TestCase):
    """Unit tests for authentication, RBAC, origin validation, and approval gates."""

    def test_token_authentication(self) -> None:
        with patch.dict(
            os.environ,
            {
                "COFFEE_MANAGER_KEY": "mgr-secret",
                "COFFEE_BARISTA_KEY": "bar-secret",
                "COFFEE_CUSTOMER_KEY": "cust-secret",
            },
        ):
            self.assertEqual(authenticate_token("mgr-secret"), Role.MANAGER)
            self.assertEqual(authenticate_token("bar-secret"), Role.BARISTA)
            self.assertEqual(
                validate_bearer_header("Bearer cust-secret"), Role.CUSTOMER
            )
            with self.assertRaises(AuthorizationError):
                authenticate_token("wrong-secret")
            with self.assertRaises(AuthorizationError):
                validate_bearer_header("Basic abc123")

    def test_rbac_tool_permissions(self) -> None:
        # Guest can browse menu, cannot check orders or sales
        self.assertEqual(authorize_tool("get_coffee_menu", Role.GUEST), Role.GUEST)
        with self.assertRaises(ToolError):
            authorize_tool("check_order_status", Role.GUEST)
        with self.assertRaises(ToolError):
            authorize_tool("get_sales_report", Role.GUEST)

        # Barista can inspect inventory, cannot read sales report
        self.assertEqual(
            authorize_tool("get_inventory_status", Role.BARISTA), Role.BARISTA
        )
        with self.assertRaises(ToolError):
            authorize_tool("get_sales_report", Role.BARISTA)

        # Manager can access sales report and cancel_order
        self.assertEqual(authorize_tool("get_sales_report", Role.MANAGER), Role.MANAGER)
        self.assertEqual(authorize_tool("cancel_order", Role.MANAGER), Role.MANAGER)

    def test_human_approval_gate(self) -> None:
        with self.assertRaises(ToolError):
            require_human_approval("cancel_order", approved=False)
        require_human_approval("cancel_order", approved=True)

    def test_origin_validation(self) -> None:
        self.assertTrue(validate_origin(None))
        self.assertTrue(validate_origin("http://localhost:6274"))
        self.assertFalse(validate_origin("https://evil.example.com"))


class TestSecurityMCPProtocol(unittest.IsolatedAsyncioTestCase):
    """End-to-end STDIO tests verifying RBAC and human-approval enforcement."""

    @classmethod
    def tearDownClass(cls) -> None:
        seed_database(reset=True)

    async def test_guest_role_blocked_from_sales_report(self) -> None:
        env = dict(os.environ)
        env["COFFEE_ROLE"] = "guest"
        env.pop("COFFEE_API_KEY", None)
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.server"],
            env=env,
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                menu = await session.call_tool("get_coffee_menu", {})
                self.assertFalse(menu.is_error)

                sales = await session.call_tool("get_sales_report", {})
                self.assertTrue(sales.is_error)
                self.assertIn("Permission denied", sales.content[0].text)

    async def test_cancel_order_requires_human_approval(self) -> None:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.server"],
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                denied = await session.call_tool(
                    "cancel_order",
                    {"order_id": "ORD-1002", "reason": "Customer left"},
                )
                self.assertTrue(denied.is_error)
                self.assertIn("Human approval required", denied.content[0].text)

                approved = await session.call_tool(
                    "cancel_order",
                    {
                        "order_id": "ORD-1002",
                        "reason": "Customer requested cancellation",
                        "human_approved": True,
                    },
                )
                self.assertFalse(approved.is_error)
                self.assertEqual(approved.structured_content["status"], "cancelled")


if __name__ == "__main__":
    unittest.main()
