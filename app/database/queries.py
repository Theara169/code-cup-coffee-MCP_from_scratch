"""Parameterized SQL queries for Code Cup Coffee.

All queries use `?` parameter placeholders to prevent SQL injection.
No unrestricted/arbitrary SQL execution is ever exposed to the AI.
"""

import sqlite3

from app.database.connection import get_connection


def fetch_products(
    category: str | None = None, include_out_of_stock: bool = True
) -> list[dict]:
    """Fetch products joined with inventory stock status."""
    sql = """
        SELECT
            p.id,
            p.name,
            p.category,
            p.price,
            p.description,
            CASE WHEN COALESCE(i.quantity_on_hand, 0) > 0 THEN 1 ELSE 0 END AS in_stock,
            COALESCE(i.quantity_on_hand, 0) AS quantity_on_hand,
            COALESCE(i.reorder_level, 0) AS reorder_level
        FROM products p
        LEFT JOIN inventory i ON i.product_id = p.id
        WHERE 1 = 1
    """
    params: list[object] = []

    if category is not None and category.strip():
        sql += " AND LOWER(p.category) = LOWER(?)"
        params.append(category.strip())

    if not include_out_of_stock:
        sql += " AND COALESCE(i.quantity_on_hand, 0) > 0"

    sql += " ORDER BY p.id ASC;"

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def search_products_query(keyword: str) -> list[dict]:
    """Search products by keyword across name, category, and description."""
    pattern = f"%{keyword.strip()}%"
    sql = """
        SELECT
            p.id,
            p.name,
            p.category,
            p.price,
            p.description,
            CASE WHEN COALESCE(i.quantity_on_hand, 0) > 0 THEN 1 ELSE 0 END AS in_stock
        FROM products p
        LEFT JOIN inventory i ON i.product_id = p.id
        WHERE p.name LIKE ? COLLATE NOCASE
           OR p.category LIKE ? COLLATE NOCASE
           OR p.description LIKE ? COLLATE NOCASE
        ORDER BY p.id ASC;
    """
    with get_connection() as conn:
        rows = conn.execute(sql, (pattern, pattern, pattern)).fetchall()
        return [dict(r) for r in rows]


def fetch_product_by_id(product_id: str) -> dict | None:
    """Fetch a single product by its ID."""
    sql = """
        SELECT
            p.id,
            p.name,
            p.category,
            p.price,
            p.description,
            CASE WHEN COALESCE(i.quantity_on_hand, 0) > 0 THEN 1 ELSE 0 END AS in_stock
        FROM products p
        LEFT JOIN inventory i ON i.product_id = p.id
        WHERE LOWER(p.id) = LOWER(?);
    """
    with get_connection() as conn:
        row = conn.execute(sql, (product_id.strip(),)).fetchone()
        return dict(row) if row is not None else None


def fetch_order_status(order_id: str) -> dict | None:
    """Fetch order header, customer display name, and line-item summaries."""
    order_sql = """
        SELECT
            o.id AS order_id,
            c.display_name AS customer_name,
            o.status,
            o.total,
            o.estimated_ready_minutes
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        WHERE UPPER(o.id) = UPPER(?);
    """
    items_sql = """
        SELECT
            oi.quantity,
            p.name AS product_name
        FROM order_items oi
        JOIN products p ON p.id = oi.product_id
        WHERE UPPER(oi.order_id) = UPPER(?)
        ORDER BY oi.id ASC;
    """
    with get_connection() as conn:
        order_row = conn.execute(order_sql, (order_id.strip(),)).fetchone()
        if order_row is None:
            return None
        item_rows = conn.execute(items_sql, (order_id.strip(),)).fetchall()
        result = dict(order_row)
        result["items_summary"] = [
            f"{r['quantity']}x {r['product_name']}" for r in item_rows
        ]
        return result


def fetch_sales_summary() -> dict:
    """Aggregate total orders, revenue, and average order value."""
    sql = """
        SELECT
            COUNT(*) AS total_orders,
            COALESCE(ROUND(SUM(total), 2), 0.0) AS total_revenue,
            COALESCE(ROUND(AVG(total), 2), 0.0) AS average_order_value
        FROM orders
        WHERE status != 'cancelled';
    """
    by_category_sql = """
        SELECT
            p.category,
            SUM(oi.quantity) AS units_sold,
            ROUND(SUM(oi.quantity * oi.unit_price), 2) AS revenue
        FROM order_items oi
        JOIN products p ON p.id = oi.product_id
        JOIN orders o ON o.id = oi.order_id
        WHERE o.status != 'cancelled'
        GROUP BY p.category
        ORDER BY revenue DESC;
    """
    with get_connection() as conn:
        summary = dict(conn.execute(sql).fetchone())
        categories = [dict(r) for r in conn.execute(by_category_sql).fetchall()]
        summary["revenue_by_category"] = categories
        return summary


def fetch_top_selling_products(limit: int = 5) -> list[dict]:
    """Return top-selling products ranked by units sold."""
    sql = """
        SELECT
            p.id AS product_id,
            p.name,
            p.category,
            SUM(oi.quantity) AS units_sold,
            ROUND(SUM(oi.quantity * oi.unit_price), 2) AS gross_revenue
        FROM order_items oi
        JOIN products p ON p.id = oi.product_id
        JOIN orders o ON o.id = oi.order_id
        WHERE o.status != 'cancelled'
        GROUP BY p.id, p.name, p.category
        ORDER BY units_sold DESC, gross_revenue DESC
        LIMIT ?;
    """
    with get_connection() as conn:
        rows = conn.execute(sql, (limit,)).fetchall()
        return [dict(r) for r in rows]


def fetch_inventory_report(low_stock_only: bool = False) -> list[dict]:
    """Return inventory quantities and reorder flags for all products."""
    sql = """
        SELECT
            p.id AS product_id,
            p.name,
            p.category,
            i.quantity_on_hand,
            i.reorder_level,
            CASE WHEN i.quantity_on_hand <= i.reorder_level THEN 1 ELSE 0 END AS needs_reorder
        FROM inventory i
        JOIN products p ON p.id = i.product_id
    """
    if low_stock_only:
        sql += " WHERE i.quantity_on_hand <= i.reorder_level"
    sql += " ORDER BY i.quantity_on_hand ASC, p.id ASC;"

    with get_connection() as conn:
        rows = conn.execute(sql).fetchall()
        return [dict(r) for r in rows]


def database_has_tables(conn: sqlite3.Connection) -> bool:
    """Check whether the core products table exists."""
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='products';"
    ).fetchone()
    return row is not None


def cancel_order_by_id(order_id: str) -> dict | None:
    """Cancel an order inside a transaction and return the updated order row."""
    select_sql = "SELECT id, status FROM orders WHERE UPPER(id) = UPPER(?);"
    update_sql = "UPDATE orders SET status = 'cancelled', estimated_ready_minutes = NULL WHERE UPPER(id) = UPPER(?);"
    with get_connection() as conn:
        row = conn.execute(select_sql, (order_id.strip(),)).fetchone()
        if row is None:
            return None
        if row["status"] == "cancelled":
            return {"order_id": row["id"], "already_cancelled": True}
        conn.execute(update_sql, (order_id.strip(),))
        return {"order_id": row["id"], "already_cancelled": False}
