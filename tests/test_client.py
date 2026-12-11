"""Tests for Stage 6 standalone CoffeeMCPClient."""

import json
import sys
import unittest

from app.client.coffee_client import CoffeeMCPClient


class TestCoffeeMCPClient(unittest.IsolatedAsyncioTestCase):
    """Verify full client lifecycle, capability negotiation, and error handling."""

    async def test_client_full_lifecycle(self) -> None:
        async with CoffeeMCPClient() as client:
            self.assertEqual(client.init_result.server_info.name, "code-cup-coffee-mcp")
            self.assertIsNotNone(client.init_result.capabilities.tools)
            self.assertIsNotNone(client.init_result.capabilities.resources)
            self.assertIsNotNone(client.init_result.capabilities.prompts)

            tools = await client.list_tools()
            self.assertGreaterEqual(len(tools), 8)

            res = await client.call_tool("ping", {})
            self.assertFalse(res.is_error)

            static_res, templates = await client.list_resources()
            self.assertGreaterEqual(len(static_res), 3)
            self.assertGreaterEqual(len(templates), 1)

            menu_text = await client.read_resource("coffee://menu")
            menu_json = json.loads(menu_text)
            self.assertGreaterEqual(menu_json["total_items"], 6)

            prompts = await client.list_prompts()
            self.assertGreaterEqual(len(prompts), 4)

            messages = await client.get_prompt(
                "business_reporting", {"audience": "owner"}
            )
            self.assertIn("owner", messages[0].content.text)

    async def test_unconnected_client_raises(self) -> None:
        client = CoffeeMCPClient()
        with self.assertRaises(ConnectionError):
            await client.list_tools()

    async def test_failed_server_startup_is_caught(self) -> None:
        client = CoffeeMCPClient(
            command=sys.executable,
            args=["-c", "import sys; sys.exit(1)"],
        )
        with self.assertRaises((Exception, BaseExceptionGroup)):
            async with client:
                pass


if __name__ == "__main__":
    unittest.main()
