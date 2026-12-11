import unittest

from bot.catalog import PRODUCTS
from bot.telegram_shop import cart_keyboard, cart_message_text, product_menu_keyboard


class TelegramShopKeyboardTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()