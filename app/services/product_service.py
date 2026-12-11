"""Product catalog business logic for Code Cup Coffee.

Pure domain layer delegating persistence to `app.database.queries`.
"""

from pydantic import BaseModel, Field

from app.database import queries


class CoffeeProduct(BaseModel):
    """Represents a coffee or cafe product in the Code Cup Coffee catalog."""

    id: str = Field(description="Unique product identifier, e.g., 'esp-01'")
    name: str = Field(description="Display name of the product")
    category: str = Field(description="Product category (espresso, brew, cold, pastry)")
    price: float = Field(gt=0, description="Unit price in USD")
    in_stock: bool = Field(description="Whether the product is currently available")
    description: str = Field(description="Short tasting notes or description")


class MenuResult(BaseModel):
    """Structured output for the coffee menu."""

    total_items: int = Field(description="Number of products returned")
    category_filter: str | None = Field(
        default=None, description="Applied category filter, if any"
    )
    items: list[CoffeeProduct] = Field(description="List of menu products")


class SearchResult(BaseModel):
    """Structured output for product search."""

    query: str = Field(description="Search query used")
    matches: int = Field(description="Number of matching products")
    items: list[CoffeeProduct] = Field(description="Matching products")


def _row_to_product(row: dict) -> CoffeeProduct:
    """Convert a database row dictionary into a validated CoffeeProduct."""
    return CoffeeProduct(
        id=row["id"],
        name=row["name"],
        category=row["category"],
        price=float(row["price"]),
        in_stock=bool(row["in_stock"]),
        description=row["description"],
    )


def list_menu(category: str | None = None, include_out_of_stock: bool = True) -> MenuResult:
    """Return the coffee menu from the database, optionally filtered."""
    rows = queries.fetch_products(
        category=category,
        include_out_of_stock=include_out_of_stock,
    )
    items = [_row_to_product(r) for r in rows]
    return MenuResult(
        total_items=len(items),
        category_filter=category.strip().lower() if category and category.strip() else None,
        items=items,
    )


def search_products(query: str) -> SearchResult:
    """Search products in the database by keyword."""
    cleaned = query.strip()
    if not cleaned:
        raise ValueError("Search query cannot be empty.")

    rows = queries.search_products_query(cleaned)
    items = [_row_to_product(r) for r in rows]
    return SearchResult(query=cleaned, matches=len(items), items=items)


def get_product_by_id(product_id: str) -> CoffeeProduct:
    """Retrieve a single product from the database by its unique ID."""
    cleaned = product_id.strip()
    if not cleaned:
        raise ValueError("Product ID cannot be empty.")

    row = queries.fetch_product_by_id(cleaned)
    if row is None:
        raise ValueError(f"Product '{product_id}' was not found.")
    return _row_to_product(row)
