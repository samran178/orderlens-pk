from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Optional


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "orders.db"


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT,
                city TEXT,
                address TEXT,
                items TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                cod_amount INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Pending',
                risk_score INTEGER NOT NULL DEFAULT 0,
                risk_label TEXT NOT NULL DEFAULT 'Low',
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def create_order(order: Dict[str, object]) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO orders (
                customer_name, phone, city, address, items, quantity,
                cod_amount, status, risk_score, risk_label, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order["customer_name"],
                order["phone"],
                order["city"],
                order["address"],
                order["items"],
                order["quantity"],
                order["cod_amount"],
                order.get("status", "Pending"),
                order["risk_score"],
                order["risk_label"],
                order["notes"],
            ),
        )
        return int(cursor.lastrowid)


def list_orders(status: Optional[str] = None, city: Optional[str] = None) -> List[sqlite3.Row]:
    query = "SELECT * FROM orders WHERE 1=1"
    params = []

    if status:
        query += " AND status = ?"
        params.append(status)

    if city:
        query += " AND city LIKE ?"
        params.append(f"%{city}%")

    query += " ORDER BY id DESC"

    with get_connection() as connection:
        return connection.execute(query, params).fetchall()


def get_order(order_id: int) -> sqlite3.Row | None:
    with get_connection() as connection:
        return connection.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()


def update_status(order_id: int, status: str) -> None:
    with get_connection() as connection:
        connection.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (status, order_id),
        )


def delete_order(order_id: int) -> None:
    with get_connection() as connection:
        connection.execute("DELETE FROM orders WHERE id = ?", (order_id,))


def dashboard_summary() -> Dict[str, object]:
    with get_connection() as connection:
        total_orders = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        pending_orders = connection.execute("SELECT COUNT(*) FROM orders WHERE status = 'Pending'").fetchone()[0]
        shipped_orders = connection.execute("SELECT COUNT(*) FROM orders WHERE status = 'Shipped'").fetchone()[0]
        delivered_orders = connection.execute("SELECT COUNT(*) FROM orders WHERE status = 'Delivered'").fetchone()[0]
        total_cod = connection.execute("SELECT COALESCE(SUM(cod_amount), 0) FROM orders").fetchone()[0]
        high_risk = connection.execute("SELECT COUNT(*) FROM orders WHERE risk_label = 'High'").fetchone()[0]

        city_rows = connection.execute(
            """
            SELECT city, COUNT(*) as total
            FROM orders
            WHERE city IS NOT NULL AND city != ''
            GROUP BY city
            ORDER BY total DESC
            LIMIT 5
            """
        ).fetchall()

    return {
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "shipped_orders": shipped_orders,
        "delivered_orders": delivered_orders,
        "total_cod": total_cod,
        "high_risk": high_risk,
        "top_cities": city_rows,
    }
