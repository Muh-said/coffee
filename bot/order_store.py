import html
import json
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

from bot.orders import Order


def save_order(
    order: Order,
    telegram_id: int,
    username: str,
    database_path: Path,
) -> str:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    order_id = uuid.uuid4().hex[:8].upper()
    with closing(sqlite3.connect(database_path)) as connection, connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                telegram_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                fulfillment TEXT NOT NULL,
                address TEXT NOT NULL,
                note TEXT NOT NULL,
                items_json TEXT NOT NULL,
                total INTEGER NOT NULL,
                sheet_synced INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(orders)")
        }
        if "sheet_synced" not in columns:
            connection.execute(
                "ALTER TABLE orders ADD COLUMN sheet_synced INTEGER NOT NULL DEFAULT 0"
            )
        connection.execute(
            """INSERT INTO orders (
                order_id, telegram_id, username, customer_name, phone,
                fulfillment, address, note, items_json, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                order_id,
                telegram_id,
                username,
                order.customer_name,
                order.phone,
                order.fulfillment,
                order.address,
                order.note,
                json.dumps([line.__dict__ for line in order.lines], ensure_ascii=False),
                order.total,
            ),
        )
    return order_id


def format_order(order_id: str, order: Order, telegram_id: int) -> str:
    items = "\n".join(
        f"• {html.escape(line.name)} × {line.quantity} = "
        f"{line.unit_price * line.quantity:,} so'm"
        for line in order.lines
    )
    fulfillment = "Yetkazib berish" if order.fulfillment == "delivery" else "Olib ketish"
    details = [
        f"☕ <b>Yangi buyurtma #{order_id}</b>",
        f"Mijoz: {html.escape(order.customer_name)}",
        f"Telefon: {html.escape(order.phone)}",
        f"Telegram ID: <code>{telegram_id}</code>",
        f"Turi: {fulfillment}",
    ]
    if order.address:
        details.append(f"Manzil: {html.escape(order.address)}")
    if order.note:
        details.append(f"Izoh: {html.escape(order.note)}")
    details.extend(["", items, "", f"<b>Jami: {order.total:,} so'm</b>"])
    return "\n".join(details)