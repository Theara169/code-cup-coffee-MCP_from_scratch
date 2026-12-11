"""Create schema and seed realistic Code Cup Coffee data (SQLite).

Tables created:
- products
- customers
- orders
- order_items
- inventory

Run standalone:
    python -m scripts.seed_database
"""

from app.database.connection import get_connection
from app.database.queries import database_has_tables

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL CHECK (price > 0),
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name TEXT NOT NULL,
    loyalty_tier TEXT NOT NULL DEFAULT 'standard'
);

CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    status TEXT NOT NULL,
    subtotal REAL NOT NULL,
    tax_amount REAL NOT NULL,
    total REAL NOT NULL,
    estimated_ready_minutes INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price REAL NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS inventory (
    product_id TEXT PRIMARY KEY,
    quantity_on_hand INTEGER NOT NULL CHECK (quantity_on_hand >= 0),
    reorder_level INTEGER NOT NULL DEFAULT 10,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);
"""


def seed_database(reset: bool = False) -> None:
    """Create all 5 tables and insert realistic sample data."""
    with get_connection() as conn:
        if reset:
            conn.executescript(
                """
                DROP TABLE IF EXISTS order_items;
                DROP TABLE IF EXISTS orders;
                DROP TABLE IF EXISTS inventory;
                DROP TABLE IF EXISTS customers;
                DROP TABLE IF EXISTS products;
                """
            )

        conn.executescript(SCHEMA_SQL)

        existing = conn.execute("SELECT COUNT(*) FROM products;").fetchone()[0]
        if existing > 0:
            return

        products = [
            ("esp-01", "Double Espresso", "espresso", 3.50, "Rich, velvety double shot of our house dark roast."),
            ("esp-02", "Caramel Macchiato", "espresso", 4.75, "Espresso layered with steamed milk, vanilla, and caramel drizzle."),
            ("brw-01", "Ethiopia Pour-Over", "brew", 4.50, "Single-origin light roast with bright blueberry and jasmine notes."),
            ("cld-01", "Nitro Cold Brew", "cold", 5.00, "Slow-steeped 18-hour cold brew infused with nitrogen for a creamy head."),
            ("cld-02", "Iced Matcha Latte", "cold", 5.25, "Ceremonial-grade matcha whisked with oat milk over ice."),
            ("pst-01", "Almond Croissant", "pastry", 4.25, "Flaky butter croissant filled with toasted almond frangipane."),
        ]
        conn.executemany(
            "INSERT INTO products (id, name, category, price, description) VALUES (?, ?, ?, ?, ?);",
            products,
        )

        inventory_rows = [
            ("esp-01", 48, 15),
            ("esp-02", 32, 10),
            ("brw-01", 18, 10),
            ("cld-01", 25, 10),
            ("cld-02", 0, 8),   # Out of stock -> triggers low-stock alert & order validation
            ("pst-01", 7, 10),  # Low stock (below reorder_level=10)
        ]
        conn.executemany(
            "INSERT INTO inventory (product_id, quantity_on_hand, reorder_level) VALUES (?, ?, ?);",
            inventory_rows,
        )

        customers = [
            (1, "Alice M.", "gold"),
            (2, "Bob K.", "standard"),
            (3, "Charlie T.", "silver"),
        ]
        conn.executemany(
            "INSERT INTO customers (id, display_name, loyalty_tier) VALUES (?, ?, ?);",
            customers,
        )

        orders = [
            ("ORD-1001", 1, "ready_for_pickup", 11.25, 0.90, 12.15, 0),
            ("ORD-1002", 2, "preparing", 5.00, 0.40, 5.40, 4),
            ("ORD-1003", 3, "completed", 9.25, 0.74, 9.99, None),
            ("ORD-1004", 1, "completed", 13.50, 1.08, 14.58, None),
        ]
        conn.executemany(
            """
            INSERT INTO orders (id, customer_id, status, subtotal, tax_amount, total, estimated_ready_minutes)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            orders,
        )

        order_items = [
            ("ORD-1001", "esp-01", 2, 3.50),
            ("ORD-1001", "pst-01", 1, 4.25),
            ("ORD-1002", "cld-01", 1, 5.00),
            ("ORD-1003", "brw-01", 1, 4.50),
            ("ORD-1003", "esp-02", 1, 4.75),
            ("ORD-1004", "esp-01", 1, 3.50),
            ("ORD-1004", "cld-01", 2, 5.00),
        ]
        conn.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?);",
            order_items,
        )


def ensure_database_initialized() -> None:
    """Create and seed the database automatically if tables do not exist yet."""
    with get_connection() as conn:
        if database_has_tables(conn):
            return
    seed_database(reset=False)


if __name__ == "__main__":
    seed_database(reset=True)
    print("Database seeded successfully.")
