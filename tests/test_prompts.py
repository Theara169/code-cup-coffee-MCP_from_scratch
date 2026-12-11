"""End-to-end MCP STDIO protocol tests for Stage 4 prompts."""

import sys
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class TestMCPPrompts(unittest.IsolatedAsyncioTestCase):
    """Verify prompt discovery (prompts/list) and retrieval (prompts/get)."""

    async def test_prompts_over_stdio(self) -> None:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.server"],
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                prompts_result = await session.list_prompts()
                prompt_names = {p.name for p in prompts_result.prompts}
                for expected in (
                    "customer_support",
                    "sales_analysis",
                    "product_recommendation",
                    "business_reporting",
                ):
                    self.assertIn(expected, prompt_names)

                support = await session.get_prompt(
                    "customer_support",
                    {"customer_issue": "My drink was cold", "order_id": "ORD-1001"},
                )
                self.assertEqual(len(support.messages), 1)
                self.assertIn("ORD-1001", support.messages[0].content.text)

                sales = await session.get_prompt(
                    "sales_analysis",
                    {"focus_period": "Q4", "category": "espresso"},
                )
                self.assertEqual(len(sales.messages), 2)
                self.assertEqual(sales.messages[0].role, "user")
                self.assertEqual(sales.messages[1].role, "assistant")

                rec = await session.get_prompt(
                    "product_recommendation",
                    {"taste_preference": "fruity pour-over", "dietary_note": "nut-free"},
                )
                self.assertIn("fruity pour-over", rec.messages[0].content.text)
                self.assertIn("nut-free", rec.messages[0].content.text)

                report = await session.get_prompt(
                    "business_reporting",
                    {"audience": "founder"},
                )
                self.assertIn("founder", report.messages[0].content.text)


if __name__ == "__main__":
    unittest.main()
