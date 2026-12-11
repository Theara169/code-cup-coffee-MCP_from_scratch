"""Order calculation and status business logic for Code Cup Coffee.

Pure domain layer backed by `app.database.queries` and `product_service`.
"""

from pydantic import BaseModel, Field

from app.database import queries
from app.services.product_service import get_product_by_id


class OrderItemRequest(BaseModel):
    """A single line item requested for order calculation."""

    product_id: str = Field(description="Product ID from the Code Cup Coffee catalog")
    quantity: int = Field(gt=0, description="Quantity ordered (must be >= 1)")


class OrderLineBreakdown(BaseModel):
    """Calculated line item with unit price and line subtotal."""

    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    line_total: float


class OrderTotalResult(BaseModel):
    """Structured output for order total calculation."""

    items: list[OrderLineBreakdown]
    subtotal: float
    tax_rate: float
    tax_amount: float
    total: float


class OrderStatusResult(BaseModel):
    """Structured output for customer order status."""

    order_id: str
    customer_name: str
    status: str = Field(description="Current fulfillment status")
    items_summary: list[str]
    total: float
    estimated_ready_minutes: int | None = Field(
        default=None, description="Minutes until ready, if still in progress"
    )


class CancelOrderResult(BaseModel):
    """Structured output for cancelling an order."""

    order_id: str
    status: str
    reason: str


def calculate_order_total(
    items: list[OrderItemRequest], tax_rate: float = 0.08
) -> OrderTotalResult:
    """Calculate subtotal, tax, and total for a list of order items."""
    if not items:
        raise ValueError("Order must contain at least one item.")
    if tax_rate < 0 or tax_rate > 0.5:
        raise ValueError("tax_rate must be between 0.0 and 0.5.")

    breakdowns: list[OrderLineBreakdown] = []
    subtotal = 0.0

    for item in items:
        product = get_product_by_id(item.product_id)
        if not product.in_stock:
            raise ValueError(
                f"Product '{product.name}' ({product.id}) is currently out of stock."
            )
        line_total = round(product.price * item.quantity, 2)
        subtotal += line_total
        breakdowns.append(
            OrderLineBreakdown(
                product_id=product.id,
                product_name=product.name,
                quantity=item.quantity,
                unit_price=product.price,
                line_total=line_total,
            )
        )

    subtotal = round(subtotal, 2)
    tax_amount = round(subtotal * tax_rate, 2)
    total = round(subtotal + tax_amount, 2)

    return OrderTotalResult(
        items=breakdowns,
        subtotal=subtotal,
        tax_rate=tax_rate,
        tax_amount=tax_amount,
        total=total,
    )


def get_order_status(order_id: str) -> OrderStatusResult:
    """Look up the status of an existing order in the database."""
    cleaned = order_id.strip()
    if not cleaned:
        raise ValueError("Order ID cannot be empty.")

    row = queries.fetch_order_status(cleaned)
    if row is None:
        raise ValueError(f"Order '{order_id}' was not found.")

    return OrderStatusResult(**row)


def cancel_order(order_id: str, reason: str) -> CancelOrderResult:
    """Cancel an order in the database after validation."""
    cleaned_id = order_id.strip()
    cleaned_reason = reason.strip()
    if not cleaned_id:
        raise ValueError("Order ID cannot be empty.")
    if not cleaned_reason:
        raise ValueError("Cancellation reason is required.")

    outcome = queries.cancel_order_by_id(cleaned_id)
    if outcome is None:
        raise ValueError(f"Order '{order_id}' was not found.")
    if outcome["already_cancelled"]:
        raise ValueError(f"Order '{outcome['order_id']}' is already cancelled.")

    return CancelOrderResult(
        order_id=outcome["order_id"],
        status="cancelled",
        reason=cleaned_reason,
    )
