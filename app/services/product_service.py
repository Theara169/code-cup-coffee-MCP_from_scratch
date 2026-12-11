"""Product catalog business logic for Code Cup Coffee.

Pure domain logic with no MCP protocol dependencies.
In Stage 5, the in-memory catalog will be replaced by PostgreSQL queries
without changing the service interface or MCP tool contracts.
"""

from pydantic import BaseModel, Field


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


# In-memory Stage 2 catalog (replaced by PostgreSQL in Stage 5)
_CATALOG: list[CoffeeProduct] = [
    CoffeeProduct(
        id="esp-01",
        name="Double Espresso",
        category="espresso",
        price=3.50,
        in_stock=True,
        description="Rich, velvety double shot of our house dark roast.",
    ),
    CoffeeProduct(
        id="esp-02",
        name="Caramel Macchiato",
        category="espresso",
        price=4.75,
        in_stock=True,
        description="Espresso layered with steamed milk, vanilla, and caramel drizzle.",
    ),
    CoffeeProduct(
        id="brw-01",
        name="Ethiopia Pour-Over",
        category="brew",
        price=4.50,
        in_stock=True,
        description="Single-origin light roast with bright blueberry and jasmine notes.",
    ),
    CoffeeProduct(
        id="cld-01",
        name="Nitro Cold Brew",
        category="cold",
        price=5.00,
        in_stock=True,
        description="Slow-steeped 18-hour cold brew infused with nitrogen for a creamy head.",
    ),
    CoffeeProduct(
        id="cld-02",
        name="Iced Matcha Latte",
        category="cold",
        price=5.25,
        in_stock=False,
        description="Ceremonial-grade matcha whisked with oat milk over ice.",
    ),
    CoffeeProduct(
        id="pst-01",
        name="Almond Croissant",
        category="pastry",
        price=4.25,
        in_stock=True,
        description="Flaky butter croissant filled with toasted almond frangipane.",
    ),
]


def list_menu(category: str | None = None, include_out_of_stock: bool = True) -> MenuResult:
    """Return the coffee menu, optionally filtered by category and stock status."""
    items = _CATALOG

    if category is not None and category.strip():
        normalized = category.strip().lower()
        items = [p for p in items if p.category.lower() == normalized]

    if not include_out_of_stock:
        items = [p for p in items if p.in_stock]

    return MenuResult(
        total_items=len(items),
        category_filter=category.strip().lower() if category and category.strip() else None,
        items=items,
    )


def search_products(query: str) -> SearchResult:
    """Search products by keyword across name, category, and description."""
    cleaned = query.strip().lower()
    if not cleaned:
        raise ValueError("Search query cannot be empty.")

    matches = [
        p
        for p in _CATALOG
        if cleaned in p.name.lower()
        or cleaned in p.category.lower()
        or cleaned in p.description.lower()
    ]
    return SearchResult(query=query.strip(), matches=len(matches), items=matches)


def get_product_by_id(product_id: str) -> CoffeeProduct:
    """Retrieve a single product by its unique ID."""
    cleaned = product_id.strip().lower()
    if not cleaned:
        raise ValueError("Product ID cannot be empty.")

    for product in _CATALOG:
        if product.id.lower() == cleaned:
            return product

    raise ValueError(f"Product '{product_id}' was not found.")
