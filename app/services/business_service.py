"""Business information and policies service for Code Cup Coffee.

Pure domain data/logic separated from MCP resource handlers.
"""

from pydantic import BaseModel, Field


class BusinessInfo(BaseModel):
    """Core business profile for Code Cup Coffee."""

    name: str
    tagline: str
    founded_year: int
    headquarters: str
    hours: dict[str, str]
    contact_email: str
    support_phone: str
    specialties: list[str] = Field(description="Signature offerings")


def get_business_info() -> BusinessInfo:
    """Return structured business information for Code Cup Coffee."""
    return BusinessInfo(
        name="Code Cup Coffee",
        tagline="Precision-brewed coffee for builders and thinkers.",
        founded_year=2023,
        headquarters="128 Roastery Lane, Seattle, WA 98101",
        hours={
            "monday_friday": "06:30 - 19:00",
            "saturday_sunday": "07:30 - 18:00",
        },
        contact_email="hello@codecupcoffee.example",
        support_phone="+1-555-019-2026",
        specialties=[
            "Single-origin pour-overs",
            "Nitrogen-infused cold brew",
            "Small-batch house dark roast espresso",
        ],
    )


def get_business_policies_markdown() -> str:
    """Return Code Cup Coffee customer and order policies in Markdown."""
    return """# Code Cup Coffee — Business Policies

## 1. Order Pickup & Hold Policy
- Orders are prepared fresh upon confirmation.
- Ready orders are held at the pickup counter for up to **45 minutes**.
- After 45 minutes, iced or hot drinks may be discarded for quality and food safety.

## 2. Refunds & Remakes
- If your drink is incorrect or does not meet quality standards, we will remake it immediately at no charge or issue a full refund within **24 hours** of purchase.
- Pastry items are eligible for a refund or exchange if unopened/untouched.

## 3. Allergen & Dietary Notice
- Almond Croissants contain **tree nuts (almonds), wheat, dairy, and eggs**.
- Oat milk is available as a dairy-free alternative, though shared steaming equipment is used.

## 4. Data & Privacy
- Order status lookups only expose order ID, first name + last initial, item summary, and pickup timing.
"""
