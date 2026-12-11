"""Business information and policy MCP resources for Code Cup Coffee."""

from mcp.server import MCPServer

from app.services import business_service


def register_business_resources(mcp: MCPServer) -> None:
    """Register business info and policy resources on the MCPServer."""

    @mcp.resource(
        "coffee://business/info",
        name="business_info",
        title="Code Cup Coffee Business Information",
        description="Store profile, hours, location, and contact details in JSON format.",
        mime_type="application/json",
    )
    async def get_business_info_resource() -> str:
        """Read-only JSON representation of Code Cup Coffee business details."""
        info = business_service.get_business_info()
        return info.model_dump_json(indent=2)

    @mcp.resource(
        "coffee://business/policies",
        name="business_policies",
        title="Code Cup Coffee Business Policies",
        description="Pickup, refund, allergen, and privacy policies in Markdown format.",
        mime_type="text/markdown",
    )
    async def get_business_policies_resource() -> str:
        """Read-only Markdown document describing store policies."""
        return business_service.get_business_policies_markdown()
