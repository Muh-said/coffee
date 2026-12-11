import logging
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from bot.catalog import PRODUCTS
from bot.order_store import format_order, save_order
from bot.orders import InvalidOrder, PHONE_PATTERN, build_order

router = Router()
logger = logging.getLogger("coffee_bot.telegram_shop")
_carts: dict[int, dict[str, int]] = {}


class CheckoutState(StatesGroup):
    name = State()
    phone = State()
    fulfillment = State()
    address = State()
    note = State()


def product_menu_keyboard(cart: dict[str, int]) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=(
                    f"{product['name']} · {product['price']:,} so'm"
                    + (f" ({cart[product_id]} ta)" if cart.get(product_id) else "")
                ),
                callback_data=f"shop:add:{product_id}",
            )
        ]
        for product_id, product in PRODUCTS.items()
    ]
    rows.append(
        [
            InlineKeyboardButton(
                text=f"🛒 Savat ({sum(cart.values())} ta)",
                callback_data="shop:cart",
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cart_message_text(cart: dict[str, int]) -> str:
    if not cart:
        return "Savat hozircha bo'sh. Menyudan mahsulot tanlang."

    lines = []
    total = 0
    for product_id, quantity in cart.items():
        product = PRODUCTS[product_id]
        line_total = product["price"] * quantity
        total += line_total
        lines.append(
            f"• {product['name']} × {quantity} — {line_total:,} so'm"
        )
    return "🛒 <b>Savatingiz</b>\n\n" + "\n".join(lines) + f"\n\n<b>Jami: {total:,} so'm</b>"


def cart_keyboard(cart: dict[str, int]) -> InlineKeyboardMarkup:
    rows = []
    for product_id in cart:
        name = PRODUCTS[product_id]["name"]
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"− {name}", callback_data=f"shop:dec:{product_id}"
                ),
                InlineKeyboardButton(
                    text=f"+ {name}", callback_data=f"shop:inc:{product_id}"
                ),
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(text="⬅️ Menyu", callback_data="shop:menu"),
            InlineKeyboardButton(text="✅ Buyurtma berish", callback_data="shop:checkout"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(Command("cancel"), StateFilter("*"))
async def cancel_checkout(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Buyurtma bekor qilindi.", reply_markup=ReplyKeyboardRemove())


@router.callback_query(F.data == "shop:menu")
async def show_product_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if isinstance(callback.message, Message):
        cart = _carts.get(callback.from_user.id, {})
        await callback.message.edit_text(
            "☕ <b>Qahvani tanlang</b>\nNarxlar so'mda. Tanlaganlaringiz savatga qo'shiladi.",
            reply_markup=product_menu_keyboard(cart),
        )


@router.callback_query(F.data.startswith("shop:add:"))
async def add_product(callback: CallbackQuery) -> None:
    product_id = callback.data.rsplit(":", 1)[-1]
    if product_id not in PRODUCTS:
        await callback.answer("Mahsulot topilmadi.", show_alert=True)
        return

    cart = _carts.setdefault(callback.from_user.id, {})
    if cart.get(product_id, 0) >= 20:
        await callback.answer("Bir mahsulotdan 20 tagacha buyurtma berish mumkin.", show_alert=True)
        return
    cart[product_id] = cart.get(product_id, 0) + 1
    await callback.answer("Savatga qo'shildi.")
    if isinstance(callback.message, Message):
        await callback.message.edit_reply_markup(reply_markup=product_menu_keyboard(cart))


@router.callback_query(F.data == "shop:cart")
async def show_cart(callback: CallbackQuery) -> None:
    await callback.answer()
    if isinstance(callback.message, Message):
        cart = _carts.get(callback.from_user.id, {})
        await callback.message.edit_text(
            cart_message_text(cart), reply_markup=cart_keyboard(cart), parse_mode="HTML"
        )


@router.callback_query(F.data.startswith(("shop:inc:", "shop:dec:")))
async def change_cart_quantity(callback: CallbackQuery) -> None:
    action, product_id = callback.data.split(":")[1:]
    cart = _carts.get(callback.from_user.id, {})
    if product_id not in PRODUCTS or product_id not in cart:
        await callback.answer("Savat yangilandi.")
        return

    if action == "inc" and cart[product_id] < 20:
        cart[product_id] += 1
    elif action == "dec":
        cart[product_id] -= 1
        if cart[product_id] == 0:
            del cart[product_id]
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            cart_message_text(cart), reply_markup=cart_keyboard(cart), parse_mode="HTML"
        )


@router.callback_query(F.data == "shop:checkout")
async def begin_checkout(callback: CallbackQuery, state: FSMContext) -> None:
    cart = _carts.get(callback.from_user.id, {})
    if not cart:
        await callback.answer("Avval menyudan mahsulot tanlang.", show_alert=True)
        return

    await callback.answer()
    await state.set_state(CheckoutState.name)
    if isinstance(callback.message, Message):
        await callback.message.answer(
            "Buyurtma uchun ismingizni yuboring. Bekor qilish uchun /cancel yozing.",
            reply_markup=ReplyKeyboardRemove(),
        )


@router.message(CheckoutState.name, F.text)
async def receive_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not name or len(name) > 80:
        await message.answer("Ism 1 dan 80 belgigacha bo'lishi kerak. Qayta kiriting.")
        return
    await state.update_data(name=name)
    await state.set_state(CheckoutState.phone)
    await message.answer("Telefon raqamingizni yuboring (masalan, +998 90 123 45 67).")


@router.message(CheckoutState.phone, F.text)
async def receive_phone(message: Message, state: FSMContext) -> None:
    phone = message.text.strip()
    if not PHONE_PATTERN.fullmatch(phone):
        await message.answer("Telefon raqam formati noto'g'ri. Masalan: +998 90 123 45 67")
        return
    await state.update_data(phone=phone)
    await state.set_state(CheckoutState.fulfillment)
    await message.answer(
        "Buyurtmani qanday olasiz?",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="Olib ketaman"), KeyboardButton(text="Yetkazib berish")]],
            resize_keyboard=True,
            one_time_keyboard=True,
        ),
    )


@router.message(CheckoutState.fulfillment, F.text)
async def receive_fulfillment(message: Message, state: FSMContext) -> None:
    if message.text == "Olib ketaman":
        await state.update_data(fulfillment="pickup", address="")
        await state.set_state(CheckoutState.note)
        await message.answer(
            "Buyurtmaga izoh bormi? Bo'lmasa «Izohsiz» tugmasini bosing.",
            reply_markup=ReplyKeyboardMarkup(
                keyboard=[[KeyboardButton(text="Izohsiz")]],
                resize_keyboard=True,
                one_time_keyboard=True,
            ),
        )
    elif message.text == "Yetkazib berish":
        await state.update_data(fulfillment="delivery")
        await state.set_state(CheckoutState.address)
        await message.answer(
            "Yetkazib berish manzilini yuboring.",
            reply_markup=ReplyKeyboardRemove(),
        )
    else:
        await message.answer("Tugmalardan birini tanlang: Olib ketaman yoki Yetkazib berish.")


@router.message(CheckoutState.address, F.text)
async def receive_address(message: Message, state: FSMContext) -> None:
    address = message.text.strip()
    if not address or len(address) > 250:
        await message.answer("Manzilni 1 dan 250 belgigacha qilib qayta yuboring.")
        return
    await state.update_data(address=address)
    await state.set_state(CheckoutState.note)
    await message.answer(
        "Buyurtmaga izoh bormi? Bo'lmasa «Izohsiz» tugmasini bosing.",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="Izohsiz")]],
            resize_keyboard=True,
            one_time_keyboard=True,
        ),
    )


@router.message(CheckoutState.note, F.text)
async def finish_checkout(
    message: Message,
    state: FSMContext,
    bot: Bot,
    database_path: Path,
    admin_chat_id: str,
) -> None:
    note = "" if message.text.strip() == "Izohsiz" else message.text.strip()
    cart = _carts.get(message.from_user.id, {})
    data = await state.get_data()
    payload = {
        "items": [
            {"id": product_id, "quantity": quantity}
            for product_id, quantity in cart.items()
        ],
        "name": data.get("name", ""),
        "phone": data.get("phone", ""),
        "fulfillment": data.get("fulfillment", ""),
        "address": data.get("address", ""),
        "note": note,
    }
    try:
        order = build_order(payload, telegram_name=message.from_user.full_name)
    except InvalidOrder as exc:
        await state.clear()
        await message.answer(
            f"Buyurtmani tekshirishda muammo: {exc} Qaytadan boshlash uchun /menu yuboring.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    customer = message.from_user
    order_id = save_order(order, customer.id, customer.username or "", database_path)
    if admin_chat_id:
        try:
            await bot.send_message(
                int(admin_chat_id), format_order(order_id, order, customer.id)
            )
        except Exception:
            logger.exception("Admin chatga #%s buyurtmani yuborib bo'lmadi", order_id)

    _carts.pop(customer.id, None)
    await state.clear()
    await message.answer(
        f"Buyurtmangiz qabul qilindi! Raqami: #{order_id}. "
        f"Jami: {order.total:,} so'm. Tez orada siz bilan bog'lanamiz.\n\n"
        "Yana buyurtma berish uchun /menu yuboring.",
        reply_markup=ReplyKeyboardRemove(),
    )