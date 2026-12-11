import unittest
from typing import cast
from unittest.mock import AsyncMock

from aiogram.types import WebAppInfo

from bot.catalog import PRODUCTS
from bot.keyboards import main_menu_keyboard
from bot.notifications import notify_admin
from bot.orders import build_order
from bot.telegram_shop import cart_keyboard, cart_message_text, product_menu_keyboard


class TelegramShopKeyboardTests(unittest.TestCase):
    def test_persistent_main_keyboard_has_chat_order_and_mini_app_buttons(self):
        keyboard = main_menu_keyboard("https://coffee.example.uz")
        buttons = keyboard.keyboard[0]

        self.assertTrue(keyboard.is_persistent)
        self.assertEqual(buttons[0].text, "🛒 Botda buyurtma")
        self.assertEqual(buttons[1].text, "Mini App")
        self.assertEqual(
            cast(WebAppInfo, buttons[1].web_app).url,
            "https://coffee.example.uz",
        )

    def test_main_keyboard_keeps_chat_order_when_webapp_is_not_configured(self):
        keyboard = main_menu_keyboard("")

        self.assertEqual(
            [button.text for button in keyboard.keyboard[0]],
            ["🛒 Botda buyurtma"],
        )

    def test_product_menu_contains_every_catalog_product(self):
        keyboard = product_menu_keyboard({})
        callback_data = [button.callback_data for row in keyboard.inline_keyboard for button in row]

        self.assertEqual(
            {data for data in callback_data if data and data.startswith("shop:add:")},
            {f"shop:add:{product_id}" for product_id in PRODUCTS},
        )
        self.assertIn("shop:cart", callback_data)

    def test_cart_summary_uses_catalog_prices(self):
        summary = cart_message_text({"latte": 2})

        self.assertIn(PRODUCTS["latte"]["name"], summary)
        self.assertIn("60,000 so'm", summary)

    def test_cart_keyboard_exposes_quantity_and_checkout_actions(self):
        keyboard = cart_keyboard({"latte": 1})
        callback_data = [button.callback_data for row in keyboard.inline_keyboard for button in row]

        self.assertIn("shop:inc:latte", callback_data)
        self.assertIn("shop:dec:latte", callback_data)
        self.assertIn("shop:checkout", callback_data)


class AdminNotificationTests(unittest.IsolatedAsyncioTestCase):
    def make_order(self):
        return build_order(
            {
                "items": [{"id": "latte", "quantity": 1}],
                "name": "Ali",
                "phone": "+998 90 123 45 67",
                "fulfillment": "pickup",
                "address": "",
                "note": "",
            }
        )

    async def test_missing_admin_id_does_not_claim_notification_succeeded(self):
        bot = AsyncMock()

        sent = await notify_admin(bot, "", "ORDER1", self.make_order(), 123)

        self.assertFalse(sent)
        bot.send_message.assert_not_awaited()

    async def test_non_numeric_admin_id_is_rejected(self):
        bot = AsyncMock()

        sent = await notify_admin(
            bot, "@coffee_admin", "ORDER1", self.make_order(), 123
        )

        self.assertFalse(sent)
        bot.send_message.assert_not_awaited()

    async def test_admin_gets_html_formatted_order(self):
        bot = AsyncMock()

        sent = await notify_admin(bot, "9001", "ORDER1", self.make_order(), 123)

        self.assertTrue(sent)
        bot.send_message.assert_awaited_once()
        self.assertEqual(bot.send_message.await_args.args[0], 9001)
        self.assertEqual(bot.send_message.await_args.kwargs["parse_mode"], "HTML")
        self.assertIn("ORDER1", bot.send_message.await_args.args[1])


if __name__ == "__main__":
    unittest.main()