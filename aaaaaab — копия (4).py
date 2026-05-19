import asyncio
import time
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove
)
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

CUSTOMER_BOT_TOKEN = "8908187461:AAHT-RhnhHdpAkm6hDDKqTRwilWGLjHjxgk"
WORKER_BOT_TOKEN   = "8906343763:AAHiayqVtXGiad2SDV4BP2yq15WI7uG-Dac"
WORKER_CHAT_ID     = 1200329840, 7229796772

# ─────────────────────────────────────────────
#  ZERO MAKS MENYU (rasmlardan olin di)
# ─────────────────────────────────────────────
MENU = {
    "🍕 Pitsa (30sm)": [
        {"name": "Meksikanskie",        "price": 60000},
        {"name": "Myasnoy miks",        "price": 90000},
        {"name": "Pitsa Sosiska testo", "price": 65000},
        {"name": "Chetyre syra",        "price": 55000},
        {"name": "Pepperoni",           "price": 50000},
        {"name": "Margarita",           "price": 50000},
        {"name": "Pitsa kombo",         "price": 60000},
        {"name": "Kuriniy",             "price": 50000},
        {"name": "Danar pitsa",         "price": 60000},
        {"name": "Chetyre Sezon",       "price": 80000},
        {"name": "Kazy pitsa",          "price": 70000},
        {"name": "Chetyre Sezon myas.", "price": 90000},
    ],
    "🍕 Pitsa (37sm)": [
        {"name": "Meksikanskie",        "price": 75000},
        {"name": "Myasnoy miks",        "price": 110000},
        {"name": "Pitsa Sosiska testo", "price": 85000},
        {"name": "Chetyre syra",        "price": 75000},
        {"name": "Pepperoni",           "price": 75000},
        {"name": "Margarita",           "price": 60000},
        {"name": "Pitsa kombo",         "price": 80000},
        {"name": "Kuriniy",             "price": 70000},
        {"name": "Danar pitsa",         "price": 80000},
        {"name": "Chetyre Sezon",       "price": 100000},
        {"name": "Kazy pitsa",          "price": 90000},
        {"name": "Chetyre Sezon myas.", "price": 110000},
    ],
    "🍔 Burgerlar": [
        {"name": "Burger",          "price": 30000},
        {"name": "Chizburger",      "price": 33000},
        {"name": "Bigburger",       "price": 40000},
        {"name": "Dabl chizburger", "price": 45000},
        {"name": "Black Burger",    "price": 40000},
        {"name": "Burger ot shefa", "price": 50000},
        {"name": "Kuriniy burger",  "price": 35000},
        {"name": "Xod-dog burger",  "price": 35000},
    ],
    "🌯 Lavashlar": [
        {"name": "Big lavash",       "price": 30000},
        {"name": "Syrnyy lavash",    "price": 33000},
        {"name": "Tandyr lavasha",   "price": 33000},
        {"name": "Achchik lavash",   "price": 33000},
        {"name": "Kuriniy lavash",   "price": 35000},
        {"name": "Danar lavash",     "price": 35000},
        {"name": "Xaggi",            "price": 35000},
        {"name": "Xaggi s syrom",    "price": 40000},
        {"name": "Kazili xod-dog",   "price": 35000},
        {"name": "Kazili xod-dog XL","price": 40000},
        {"name": "Klab sendvich",    "price": 40000},
    ],
    "🌭 Hot-doglar": [
        {"name": "Xot-dog kichik",  "price": 18000},
        {"name": "Xot-dog king",    "price": 25000},
        {"name": "Monstr kuriniy",  "price": 35000},
        {"name": "Monstr Govyadina","price": 40000},
    ],
    "🍗 Qo'shimchalar": [
        {"name": "Fri (kartoshka)", "price": 18000},
        {"name": "Naggetsi",        "price": 28000},
        {"name": "Qanot (krylya)",  "price": 45000},
    ],
    "🥤 Ichimliklar": [
        {"name": "Napitki (shisha)", "price": 4000},   # narxi ko'rsatilmagan
        {"name": "Kofe",             "price": 10000},
        {"name": "Choy",             "price": 2000},
        {"name": "Limon choy",       "price": 5000},
    ],
    "🧇 Desertlar": [
        {"name" "xozircha mavjud emas"},
    ],
}
# Item index: "CategoryName:idx" -> item dict
ITEM_INDEX = {}
for cat, items in MENU.items():
    for idx, item in enumerate(items):
        ITEM_INDEX[f"{cat}:{idx}"] = item


class OrderState(StatesGroup):
    choosing_category = State()
    choosing_items    = State()
    entering_address  = State()
    entering_phone    = State()
    confirming        = State()


router = Router()


def fmt(amount):
    if amount == 0:
        return "Narxi so'raladi"
    return f"{amount:,} so'm".replace(",", " ")


def cart_text(cart):
    if not cart:
        return "🛒 Savat bo'sh"
    lines = ["🛒 Sizning savatingiz:\n"]
    total = 0
    for i, item in enumerate(cart, 1):
        sub = item["price"] * item["qty"]
        total += sub
        price_str = fmt(item["price"] * item["qty"]) if item["price"] > 0 else "narxi so'raladi"
        lines.append(f"{i}. {item['name']} x {item['qty']} = {price_str}")
    lines.append(f"\n💰 Jami: {fmt(total)}")
    return "\n".join(lines)


def main_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍕 Menyu"), KeyboardButton(text="🛒 Savat")],
            [KeyboardButton(text="✅ Buyurtma berish"), KeyboardButton(text="❓ Yordam")],
        ],
        resize_keyboard=True
    )


def cat_kb():
    btns = []
    for cat in MENU:
        btns.append([InlineKeyboardButton(text=cat, callback_data=f"cat_{cat}")])
    btns.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=btns)


def items_kb(category, cart):
    items = MENU[category]
    btns = []
    for idx, item in enumerate(items):
        qty = next((c["qty"] for c in cart if c["name"] == item["name"]), 0)
        key = f"{category}:{idx}"
        price_label = fmt(item["price"]) if item["price"] > 0 else "Narxi so'raladi"
        btns.append([InlineKeyboardButton(
            text=f"{item['name']} — {price_label}",
            callback_data="noop"
        )])
        if qty > 0:
            btns.append([
                InlineKeyboardButton(text="➖", callback_data=f"dec_{key}"),
                InlineKeyboardButton(text=f"{qty} ta", callback_data="noop"),
                InlineKeyboardButton(text="➕", callback_data=f"inc_{key}"),
            ])
        else:
            btns.append([
                InlineKeyboardButton(text="➕ Qo'shish", callback_data=f"inc_{key}"),
            ])
    btns.append([
        InlineKeyboardButton(text="📋 Kategoriyalar", callback_data="back_categories"),
        InlineKeyboardButton(text="🛒 Savat", callback_data="view_cart"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=btns)


def cart_kb(cart):
    btns = []
    if cart:
        btns.append([
            InlineKeyboardButton(text="✅ Buyurtma berish", callback_data="checkout"),
            InlineKeyboardButton(text="🗑 Tozalash", callback_data="clear_cart"),
        ])
    btns.append([InlineKeyboardButton(text="📋 Menyuga", callback_data="back_categories")])
    return InlineKeyboardMarkup(inline_keyboard=btns)


# ── Handlers ──────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "👋 *Zero Maks*ga xush kelibsiz!\n\n"
        "🍕 Pitsa | 🍔 Burger | 🌯 Lavash | 🌭 Hot-dog\n\n"
        "Buyurtma berish uchun *Menyu* tugmasini bosing!\n"
        "📞 Aloqa: +99899 004-11-66",
        reply_markup=main_kb(),
        parse_mode="Markdown"
    )


@router.message(F.text == "🍕 Menyu")
async def show_menu(message: Message, state: FSMContext):
    await state.set_state(OrderState.choosing_category)
    await message.answer("📋 Kategoriyani tanlang:", reply_markup=cat_kb())


@router.message(F.text == "🛒 Savat")
async def show_cart_msg(message: Message, state: FSMContext):
    data = await state.get_data()
    cart = data.get("cart", [])
    await message.answer(cart_text(cart), reply_markup=cart_kb(cart))
    @router.message(F.text == "✅ Buyurtma berish")
    async def start_checkout(message: Message, state: FSMContext):
     data = await state.get_data()
     cart = data.get("cart", [])
    if not cart:
        await message.answer("🛒 Savat bo'sh! Avval menyudan taom tanlang.")
        return
    await state.set_state(OrderState.entering_address)
    await message.answer(
        "📍 Yetkazib berish manzilini yozing:\n(Ko'cha, uy raqami, mo'ljal na'muna: stary astanafka ishonchni oldida ZeroMAx )",
        reply_markup=ReplyKeyboardRemove()
    )


@router.message(F.text == "❓ Yordam")
async def help_msg(message: Message):
    await message.answer(
        "ℹ️ *Yordam:*\n\n"
        "1️⃣ 🍕 Menyu — taomlarni ko'rish va tanlash\n"
        "2️⃣ 🛒 Savat — tanlangan taomlar\n"
        "3️⃣ ✅ Buyurtma berish — yetkazib berish\n\n"
        "📞 Tel: +99899 004-11-66\n"
        "🚗 Yetkazib berish mavjud\n"
        "🏃 O'z-o'ziga xizmat ko'rsatish ham bor",
        reply_markup=main_kb(),
        parse_mode="Markdown"
    )


@router.callback_query(F.data.startswith("cat_"))
async def cat_chosen(call: CallbackQuery, state: FSMContext):
    category = call.data[4:]
    if category not in MENU:
        await call.answer("Kategoriya topilmadi!")
        return
    data = await state.get_data()
    cart = data.get("cart", [])
    await state.set_state(OrderState.choosing_items)
    await state.update_data(current_category=category)
    await call.message.edit_text(
        f"{category}\n\nTaom tanlang:",
        reply_markup=items_kb(category, cart)
    )


@router.callback_query(F.data.startswith("inc_"))
async def add_item(call: CallbackQuery, state: FSMContext):
    key = call.data[4:]
    item_info = ITEM_INDEX.get(key)
    if not item_info:
        await call.answer("Mahsulot topilmadi!")
        return
    category = ":".join(key.split(":")[:-1])
    data = await state.get_data()
    cart = data.get("cart", [])
    existing = next((c for c in cart if c["name"] == item_info["name"]), None)
    if existing:
        existing["qty"] += 1
    else:
        cart.append({"name": item_info["name"], "price": item_info["price"], "qty": 1})
    await state.update_data(cart=cart)
    await call.message.edit_reply_markup(reply_markup=items_kb(category, cart))
    await call.answer(f"✅ {item_info['name']} savatga qo'shildi!")


@router.callback_query(F.data.startswith("dec_"))
async def dec_item(call: CallbackQuery, state: FSMContext):
    key = call.data[4:]
    item_info = ITEM_INDEX.get(key)
    if not item_info:
        await call.answer("Mahsulot topilmadi!")
        return
    category = ":".join(key.split(":")[:-1])
    data = await state.get_data()
    cart = data.get("cart", [])
    existing = next((c for c in cart if c["name"] == item_info["name"]), None)
    if existing:
        existing["qty"] -= 1
        if existing["qty"] <= 0:
            cart.remove(existing)
    await state.update_data(cart=cart)
    await call.message.edit_reply_markup(reply_markup=items_kb(category, cart))
    await call.answer("➖ Kamaytildi")


@router.callback_query(F.data == "view_cart")
async def view_cart(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cart = data.get("cart", [])
    await call.message.edit_text(cart_text(cart), reply_markup=cart_kb(cart))
    await call.answer()


@router.callback_query(F.data == "clear_cart")
async def clear_cart(call: CallbackQuery, state: FSMContext):
    await state.update_data(cart=[])
    await call.message.edit_text(
        "🗑 Savat tozalandi!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="📋 Menyuga", callback_data="back_categories")
        ]])
    )
    await call.answer("Savat bo'shatildi")


@router.callback_query(F.data == "checkout")
async def checkout(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cart = data.get("cart", [])
    if not cart:
        await call.answer("🛒 Savat bo'sh!")
        return
    await state.set_state(OrderState.entering_address)
    await call.message.answer(
        "📍 Yetkazib berish manzilini yozing:\n(Ko'cha nomi, uy raqami, mo'ljal)",
        reply_markup=ReplyKeyboardRemove()
    )
    await call.answer()


@router.message(OrderState.entering_address)
async def get_address(message: Message, state: FSMContext):
    await state.update_data(address=message.text)
    await state.set_state(OrderState.entering_phone)
    contact_kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Raqamni yuborish", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    await message.answer(
        "📱 Telefon raqamingizni yuboring:\n"
        "Yetkazuvchi siz bilan bog'lanishi uchun kerak\n\n"
        "Pastdagi tugmani bosing yoki qo'lda kiriting (+998901234567)",
        reply_markup=contact_kb
    )


@router.message(OrderState.entering_phone, F.contact)
async def get_phone_contact(message: Message, state: FSMContext):
    phone = message.contact.phone_number
    if not phone.startswith("+"):
        phone = "+" + phone
    await state.update_data(phone=phone)
    await show_confirm(message, state)


@router.message(OrderState.entering_phone, F.text)
async def get_phone_text(message: Message, state: FSMContext):
    phone = message.text.strip()
    if not (phone.startswith("+998") and len(phone) >= 13):
        await message.answer("❌ Noto'g'ri format. Masalan: +998901234567")
        return
    await state.update_data(phone=phone)
    await show_confirm(message, state)


async def show_confirm(message: Message, state: FSMContext):
    data = await state.get_data()
    cart = data.get("cart", [])
    address = data.get("address", "")
    phone = data.get("phone", "")
    total = sum(i["price"] * i["qty"] for i in cart)
    items_text = "\n".join(
        f"  • {i['name']} x {i['qty']} = {fmt(i['price'] * i['qty'])}"
        for i in cart
    )
    text = (
        "📋 *Buyurtmangizni tasdiqlang:*\n\n"
        + items_text
        + f"\n\n💰 *Jami: {fmt(total)}*"
        + f"\n📍 Manzil: {address}"
        + f"\n📱 Telefon: {phone}"
        + "\n\nTasdiqlaysizmi?"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="confirm_order"),
        InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_order"),
    ]])
    await state.set_state(OrderState.confirming)
    await message.answer(text, reply_markup=kb, parse_mode="Markdown")


@router.callback_query(F.data == "confirm_order")
async def confirm_order(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cart = data.get("cart", [])
    address = data.get("address", "")
    phone = data.get("phone", "")
    user = call.from_user
    total = sum(i["price"] * i["qty"] for i in cart)
    order_id = int(time.time()) % 100000

    items_text = "\n".join(
        f"  {i['name']} x {i['qty']} — {fmt(i['price'] * i['qty'])}"
        for i in cart
    )
    worker_msg = (
        f"🔔 YANGI BUYURTMA #{order_id}\n"
        f"{'─' * 25}\n"
        f"{items_text}\n"
        f"{'─' * 25}\n"
        f"💰 Jami: {fmt(total)}\n"
        f"📍 Manzil: {address}\n"
        f"📱 Telefon: {phone}\n"
        f"👤 Mijoz: {user.full_name}\n"
        f"🆔 TG ID: {user.id}"
    )
    worker_kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text="✅ Qabul qilish",
            callback_data=f"accept_{order_id}_{user.id}"
        ),
        InlineKeyboardButton(
            text="❌ Rad etish",
            callback_data=f"reject_{order_id}_{user.id}"
        ),
    ]])

    try:
        worker_bot = Bot(token=WORKER_BOT_TOKEN)
        await worker_bot.send_message(WORKER_CHAT_ID, worker_msg, reply_markup=worker_kb)
        await worker_bot.session.close()
    except Exception as e:
        print("Worker botga xabar yuborishda xato:", e)
        await state.clear()
    await call.message.edit_text(
        f"✅ *Buyurtma #{order_id} qabul qilindi!*\n\n"
        f"Tez orada operator siz bilan bog'lanadi.\n"
        f"📱 Telefon: {phone}\n\n"
        f"⏱ Tayyorlash vaqti: 30-45 daqiqa\n"
        f"📞 Zero Maks: +99899 004-11-66",
        parse_mode="Markdown"
    )
    await call.message.answer("Yana buyurtma berish uchun:", reply_markup=main_kb())


@router.callback_query(F.data == "cancel_order")
async def cancel_order(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("❌ Buyurtma bekor qilindi.")
    await call.message.answer("Bosh menyu:", reply_markup=main_kb())


@router.callback_query(F.data == "back_categories")
async def back_categories(call: CallbackQuery, state: FSMContext):
    await state.set_state(OrderState.choosing_category)
    await call.message.edit_text("📋 Kategoriyani tanlang:", reply_markup=cat_kb())


@router.callback_query(F.data == "back_main")
async def back_main(call: CallbackQuery, state: FSMContext):
    await call.message.delete()
    await call.message.answer("Bosh menyu:", reply_markup=main_kb())


@router.callback_query(F.data == "noop")
async def noop(call: CallbackQuery):
    await call.answer()


async def main():
    bot = Bot(token=CUSTOMER_BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    print("✅ Zero Maks boti ishga tushdi!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
    
    
