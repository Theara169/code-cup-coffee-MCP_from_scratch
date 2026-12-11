"""Tests for business service and MCP resources (Stage 3)."""

import json
import sys
import unittest

from mcp import ClientSession, MCPError, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.services import business_service


class TestBusinessService(unittest.TestCase):
    """Unit tests for business info and policies."""

    def test_business_info_and_policies(self) -> None:
        info = business_service.get_business_info()
        self.assertEqual(info.name, "Code Cup Coffee")
        self.assertGreaterEqual(len(info.specialties), 1)

        policies = business_service.get_business_policies_markdown()
        self.assertIn("Order Pickup & Hold Policy", policies)


class TestMCPResources(unittest.IsolatedAsyncioTestCase):
    """End-to-end MCP STDIO protocol tests for Stage 3 resources."""

    async def test_resources_over_stdio(self) -> None:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.server"],
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                static_res = await session.list_resources()
                static_uris = {str(r.uri) for r in static_res.resources}
                self.assertIn("coffee://menu", static_uris)
                self.assertIn("coffee://business/info", static_uris)
                self.assertIn("coffee://business/policies", static_uris)

                templates_res = await session.list_resource_templates()
                template_uris = {
                    t.uri_template for t in templates_res.resource_templates
                }
                self.assertIn("coffee://products/{product_id}", template_uris)

                menu_read = await session.read_resource("coffee://menu")
                menu_json = json.loads(menu_read.contents[0].text)
                self.assertGreaterEqual(menu_json["total_items"], 6)

                product_read = await session.read_resource("coffee://products/esp-01")
                product_json = json.loads(product_read.contents[0].text)
                self.assertEqual(product_json["name"], "Double Espresso")

                info_read = await session.read_resource("coffee://business/info")
                info_json = json.loads(info_read.contents[0].text)
                self.assertEqual(info_json["name"], "Code Cup Coffee")

                policies_read = await session.read_resource("coffee://business/policies")
                self.assertIn("Allergen & Dietary Notice", policies_read.contents[0].text)

                with self.assertRaises(MCPError):
                    await session.read_resource("coffee://products/nonexistent-99")


if __name__ == "__main__":
    unittest.main()
