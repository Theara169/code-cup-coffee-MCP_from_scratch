"""Sales reporting and inventory analytics service for Code Cup Coffee."""

from pydantic import BaseModel, Field

from app.database import queries


class CategoryRevenue(BaseModel):
    """Revenue breakdown for a single product category."""

    category: str
    units_sold: int
    revenue: float


class SalesReportResult(BaseModel):
    """Aggregated sales report across non-cancelled orders."""

    total_orders: int
    total_revenue: float
    average_order_value: float
    revenue_by_category: list[CategoryRevenue]


class TopSellingProduct(BaseModel):
    """A single product entry in the top-sellers ranking."""

    product_id: str
    name: str
    category: str
    units_sold: int
    gross_revenue: float


class TopSellingResult(BaseModel):
    """Structured output for top-selling products."""

    limit: int
    products: list[TopSellingProduct]


class InventoryItem(BaseModel):
    """Inventory status for a single catalog item."""

    product_id: str
    name: str
    category: str
    quantity_on_hand: int
    reorder_level: int
    needs_reorder: bool


class InventoryReportResult(BaseModel):
    """Structured output for inventory status checks."""

    low_stock_only: bool
    total_items: int
    items: list[InventoryItem] = Field(description="Inventory records")


def get_sales_report() -> SalesReportResult:
    """Return aggregated revenue and category breakdown from the database."""
    data = queries.fetch_sales_summary()
    return SalesReportResult(
        total_orders=data["total_orders"],
        total_revenue=float(data["total_revenue"]),
        average_order_value=float(data["average_order_value"]),
        revenue_by_category=[
            CategoryRevenue(**c) for c in data["revenue_by_category"]
        ],
    )


def get_top_selling_products(limit: int = 5) -> TopSellingResult:
    """Return the top-selling coffee products ranked by units sold."""
    if limit < 1 or limit > 20:
        raise ValueError("limit must be between 1 and 20.")

    rows = queries.fetch_top_selling_products(limit=limit)
    return TopSellingResult(
        limit=limit,
        products=[TopSellingProduct(**r) for r in rows],
    )


def get_inventory_status(low_stock_only: bool = False) -> InventoryReportResult:
    """Return current inventory levels and reorder alerts."""
    rows = queries.fetch_inventory_report(low_stock_only=low_stock_only)
    items = [
        InventoryItem(
            product_id=r["product_id"],
            name=r["name"],
            category=r["category"],
            quantity_on_hand=r["quantity_on_hand"],
            reorder_level=r["reorder_level"],
            needs_reorder=bool(r["needs_reorder"]),
        )
        for r in rows
    ]
    return InventoryReportResult(
        low_stock_only=low_stock_only,
        total_items=len(items),
        items=items,
    )
