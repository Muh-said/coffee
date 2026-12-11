import asyncio
import html
import json
import logging
import os
import sqlite3
import uuid
from pathlib import Path
from urllib.parse import urlparse

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)
from aiohttp import web
from dotenv import load_dotenv

from bot.orders import InvalidOrder, Order, build_order

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
logger = logging.getLogger("coffee_bot")
router = Router()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip() or (
    f"https://{os.getenv('RENDER_EXTERNAL_HOSTNAME', '').strip()}"
    if os.getenv("RENDER_EXTERNAL_HOSTNAME", "").strip()
    else ""
)
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
PORT = int(os.getenv("PORT", "8080"))
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(ROOT / "coffee_orders.sqlite3")))


def webapp_keyboard() -> InlineKeyboardMarkup | None:
    if not WEBAPP_URL or urlparse(WEBAPP_URL).scheme != "https":
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Menyuni ochish",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ]
        ]
    )


@router.message(CommandStart())
@router.message(Command("menu"))
async def show_menu(message: Message) -> None:
    keyboard = webapp_keyboard()
    if keyboard is None:
        text = (
            "Xush kelibsiz! Mini App tugmasini yoqish uchun .env faylida "
            "WEBAPP_URL ga ommaviy HTTPS manzilini kiriting."
        )
    else:
        text = "Xush kelibsiz! Menyudan tanlang, savatni to'ldiring va buyurtma bering."
    await message.answer(text, reply_markup=keyboard)


def save_order(order: Order, telegram_id: int, username: str) -> str:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    order_id = uuid.uuid4().hex[:8].upper()
    with sqlite3.connect(DATABASE_PATH) as connection:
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
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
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


@router.message(F.web_app_data)
async def receive_order(message: Message, bot: Bot) -> None:
    try:
        raw_data = message.web_app_data.data
        if len(raw_data) > 4096:
            raise InvalidOrder("Buyurtma ma'lumotlari juda katta.")
        payload = json.loads(raw_data)
        customer = message.from_user
        order = build_order(payload, telegram_name=customer.full_name)
    except (json.JSONDecodeError, InvalidOrder) as exc:
        await message.answer(str(exc) or "Buyurtmani tekshirib qayta yuboring.")
        return

    customer = message.from_user
    order_id = save_order(order, customer.id, customer.username or "")
    if ADMIN_CHAT_ID:
        try:
            await bot.send_message(
                int(ADMIN_CHAT_ID), format_order(order_id, order, customer.id)
            )
        except Exception:
            logger.exception("Admin chatga #%s buyurtmani yuborib bo'lmadi", order_id)

    await message.answer(
        f"Buyurtmangiz qabul qilindi! Raqami: #{order_id}. "
        f"Jami: {order.total:,} so'm. Tez orada siz bilan bog'lanamiz."
    )


async def health(_request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "service": "coffee_bot"})


async def serve_webapp(runner: web.AppRunner) -> None:
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logger.info("Mini App server http://localhost:%s manzilda ishga tushdi", PORT)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN .env faylida ko'rsatilishi kerak.")

    bot = Bot(token=BOT_TOKEN)
    dispatcher = Dispatcher()
    dispatcher.include_router(router)

    app = web.Application()
    app.router.add_get("/health", health)
    app.router.add_static("/assets/", ROOT / "webapp", show_index=False)
    app.router.add_get("/", lambda _request: web.FileResponse(ROOT / "webapp" / "index.html"))
    runner = web.AppRunner(app)
    await serve_webapp(runner)

    if WEBAPP_URL and urlparse(WEBAPP_URL).scheme == "https":
        try:
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(
                    text="Coffee",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            )
        except Exception:
            logger.exception("Telegram Mini App menyu tugmasini sozlab bo'lmadi")
    elif WEBAPP_URL:
        logger.warning("WEBAPP_URL HTTPS bo'lishi kerak; Telegram tugmasi sozlanmadi")

    try:
        await bot.delete_webhook(drop_pending_updates=False)
        await dispatcher.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass