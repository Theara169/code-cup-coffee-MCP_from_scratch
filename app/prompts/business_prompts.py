"""Reusable MCP prompt templates for Code Cup Coffee.

Prompts are user-controlled workflow templates exposed via `prompts/list`
and retrieved via `prompts/get`. They guide the LLM to combine our MCP
tools and resources consistently.
"""

from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.prompts import base
from pydantic import Field


def register_business_prompts(mcp: MCPServer) -> None:
    """Register all Code Cup Coffee prompt templates on the MCPServer."""

    @mcp.prompt(
        name="customer_support",
        title="Customer Support Assistant",
        description="Structured workflow for resolving customer inquiries, refunds, or order issues.",
    )
    def customer_support_prompt(
        customer_issue: Annotated[
            str,
            Field(description="Summary of the customer's question or issue."),
        ],
        order_id: Annotated[
            str | None,
            Field(
                default=None,
                description="Optional order ID (e.g., 'ORD-1001') if the issue is order-specific.",
            ),
        ] = None,
    ) -> list[base.Message]:
        """Generate a customer-support prompt referencing policies and order tools."""
        order_instruction = (
            f"First call `check_order_status` for order `{order_id}`."
            if order_id
            else "Ask for an order ID if the issue depends on a specific order."
        )
        return [
            base.UserMessage(
                f"Help resolve this Code Cup Coffee customer issue: {customer_issue}\n\n"
                f"Instructions:\n"
                f"1. Read `coffee://business/policies` to verify pickup, refund, and allergen rules.\n"
                f"2. {order_instruction}\n"
                f"3. Reply concisely, empathetically, and accurately."
            )
        ]

    @mcp.prompt(
        name="sales_analysis",
        title="Sales & Product Mix Analysis",
        description="Analyze Code Cup Coffee product mix, pricing tiers, and revenue drivers.",
    )
    def sales_analysis_prompt(
        focus_period: Annotated[
            str,
            Field(
                default="this week",
                description="Time period or scope for the analysis (e.g., 'this week', 'Q4').",
            ),
        ] = "this week",
        category: Annotated[
            str | None,
            Field(
                default=None,
                description="Optional product category filter (espresso, brew, cold, pastry).",
            ),
        ] = None,
    ) -> list[base.Message]:
        """Generate a multi-message sales analysis prompt."""
        scope = f"focusing on category '{category}'" if category else "across all categories"
        return [
            base.UserMessage(
                f"Perform a sales and catalog pricing analysis for Code Cup Coffee "
                f"for {focus_period} ({scope}).\n"
                f"Use `get_coffee_menu` (or `coffee://menu`) to inspect prices and stock status, "
                f"and highlight high-margin items and out-of-stock risks."
            ),
            base.AssistantMessage(
                "I will inspect the Code Cup Coffee menu and stock availability, "
                "then summarize pricing tiers, category balance, and actionable recommendations."
            ),
        ]

    @mcp.prompt(
        name="product_recommendation",
        title="Barista Product Recommendation",
        description="Recommend in-stock coffee or pastry items tailored to customer preferences.",
    )
    def product_recommendation_prompt(
        taste_preference: Annotated[
            str,
            Field(description="Flavor, roast, temperature, or drink style preference."),
        ],
        dietary_note: Annotated[
            str,
            Field(
                default="none",
                description="Any allergen or dietary constraint (e.g., 'nut-free', 'dairy-free').",
            ),
        ] = "none",
    ) -> str:
        """Generate a personalized barista recommendation prompt."""
        return (
            f"You are a knowledgeable Code Cup Coffee barista.\n"
            f"Customer taste preference: {taste_preference}\n"
            f"Dietary/allergen note: {dietary_note}\n\n"
            f"Steps:\n"
            f"1. Call `get_coffee_menu(include_out_of_stock=false)` or `search_coffee_products` "
            f"to find available items.\n"
            f"2. Cross-check `coffee://business/policies` for allergen notices.\n"
            f"3. Recommend 1-2 best matches with prices and tasting notes."
        )

    @mcp.prompt(
        name="business_reporting",
        title="Executive Business Report",
        description="Produce a structured business status report for Code Cup Coffee leadership.",
    )
    def business_reporting_prompt(
        audience: Annotated[
            str,
            Field(
                default="store manager",
                description="Target reader of the report (e.g., 'store manager', 'founder').",
            ),
        ] = "store manager",
    ) -> str:
        """Generate a structured business reporting prompt."""
        return (
            f"Prepare a concise Code Cup Coffee operational report tailored for the {audience}.\n"
            f"Gather context from:\n"
            f"- `coffee://business/info` (store profile and hours)\n"
            f"- `coffee://menu` (catalog size and out-of-stock items)\n"
            f"- `coffee://business/policies` (operational standards)\n\n"
            f"Structure the report with: Executive Summary, Catalog & Stock Health, and Next Actions."
        )
