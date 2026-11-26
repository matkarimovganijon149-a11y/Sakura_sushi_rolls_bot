import os, asyncio, sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "775533674"))
if not TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is required")

bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
DB = "orders.db"

PRODUCTS = {
    "zapechonnyi": ("Zapechonnyi", 60000, "12 dona"),
    "zapechonnyi_krab": ("Zapechonniy Krab", 60000, "9 dona"),
    "krab_cheese_california": ("Krab Cheese California", 50000, "8 dona"),
    "krab_tempura_roll": ("Krab Tempura Roll", 70000, "10 dona"),
    "chesnochniy_non": ("Chesnochniy non", 20000, "4 dona"),
    "fujin": ("Fujin", 35000, "5 dona"),
    "kappamaki": ("Kappamaki", 25000, "6 dona"),
    "sakura_set": ("Sakura Set", 100000, "Set"),
}
KFC = {
    "wings": ("Chicken Wings", 100000, "kg"),
    "fillet": ("Chicken Fillet", 80000, "kg"),
}

class Checkout(StatesGroup):
    name = State()
    phone = State()
    address = State()
    landmark = State()
    note = State()

def db_init():
    with sqlite3.connect(DB) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS orders
        (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, customer TEXT, phone TEXT,
         address TEXT, landmark TEXT, note TEXT, items TEXT, total INTEGER,
         status TEXT, created TEXT)""")

def main_kb():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🍣 Sushi"), KeyboardButton(text="🍗 KFC")],
        [KeyboardButton(text="🛒 Savatcha"), KeyboardButton(text="📦 Buyurtmalarim")],
        [KeyboardButton(text="☎️ Operator")]
    ], resize_keyboard=True)

def catalog_kb(section):
    products = PRODUCTS if section == "sushi" else KFC
    rows = []
    for key, (name, price, unit) in products.items():
        rows.append([InlineKeyboardButton(text=f"{name} — {price:,} so'm / {unit}", callback_data=f"add:{key}")])
    rows.append([InlineKeyboardButton(text="🛒 Savatcha", callback_data="cart")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def price_text(n):
    return f"{n:,}".replace(",", " ")

def cart_for(user_id):
    # in-memory basket; order confirmation is persisted to SQLite
    return carts.setdefault(user_id, {})

carts = {}

@dp.message(CommandStart())
async def start(m: Message):
    await m.answer("🌸 <b>Sakura Sushi Rolls</b>\nXush kelibsiz! Buyurtma berish uchun bo'limni tanlang.", reply_markup=main_kb())

@dp.message(F.text == "🍣 Sushi")
async def sushi(m: Message):
    await m.answer("🍣 <b>SUSHI MENYUSI</b>\nMahsulotni tanlang:", reply_markup=catalog_kb("sushi"))

@dp.message(F.text == "🍗 KFC")
async def kfc(m: Message):
    await m.answer("🍗 <b>KFC MENYUSI</b>\nVaznni tanlash uchun mahsulotni bosing:", reply_markup=catalog_kb("kfc"))

@dp.callback_query(F.data.startswith("add:"))
async def add_item(q: CallbackQuery):
    key = q.data.split(":", 1)[1]
    all_products = {**PRODUCTS, **KFC}
    name, price, unit = all_products[key]
    if key in KFC:
        # choose a weight, priced proportionally
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="250 g", callback_data=f"weight:{key}:250"),
             InlineKeyboardButton(text="500 g", callback_data=f"weight:{key}:500")],
            [InlineKeyboardButton(text="750 g", callback_data=f"weight:{key}:750"),
             InlineKeyboardButton(text="1 kg", callback_data=f"weight:{key}:1000")]
        ])
        await q.message.answer(f"<b>{name}</b>\nNarxi: {price_text(price)} so'm/kg\nVaznni tanlang:", reply_markup=kb)
    else:
        cart = cart_for(q.from_user.id)
        cart[key] = cart.get(key, 0) + 1
        await q.answer(f"{name} savatchaga qo'shildi")
        await q.message.answer(f"✅ {name} savatchaga qo'shildi.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🛒 Savatchani ko'rish", callback_data="cart")]
        ]))

@dp.callback_query(F.data.startswith("weight:"))
async def set_weight(q: CallbackQuery):
    _, key, grams = q.data.split(":")
    grams = int(grams)
    cart = cart_for(q.from_user.id)
    cart[key] = cart.get(key, 0) + grams
    name, price, _ = KFC[key]
    await q.answer("Savatchaga qo'shildi")
    await q.message.answer(f"✅ {name} — {grams} g savatchaga qo'shildi.")

def cart_summary(user_id):
    cart = cart_for(user_id)
    lines, total = [], 0
    for key, qty in cart.items():
        if key in PRODUCTS:
            name, price, unit = PRODUCTS[key]
            subtotal = price * qty
            label = f"{qty} × {unit}"
        else:
            name, price, _ = KFC[key]
            subtotal = round(price * qty / 1000)
            label = f"{qty} g"
        total += subtotal
        lines.append(f"• {name} ({label}) — {price_text(subtotal)} so'm")
    return ("\n".join(lines) if lines else "Savatchangiz hozircha bo'sh."), total

@dp.callback_query(F.data == "cart")
@dp.message(F.text == "🛒 Savatcha")
async def show_cart(event):
    user_id = event.from_user.id
    summary, total = cart_summary(user_id)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧹 Savatchani tozalash", callback_data="clear")],
        [InlineKeyboardButton(text="✅ Buyurtma berish", callback_data="checkout")]
    ])
    msg = f"🛒 <b>SAVATCHA</b>\n{summary}\n\n<b>Jami: {price_text(total)} so'm</b>\n<i>Dostavka haqi haydovchiga alohida to'lanadi.</i>"
    if isinstance(event, CallbackQuery):
        await event.message.answer(msg, reply_markup=kb)
        await event.answer()
    else:
        await event.answer(msg, reply_markup=kb)

@dp.callback_query(F.data == "clear")
async def clear_cart(q: CallbackQuery):
    carts[q.from_user.id] = {}
    await q.answer("Savatcha tozalandi")
    await q.message.answer("Savatcha tozalandi.")

@dp.callback_query(F.data == "checkout")
async def checkout(q: CallbackQuery, state: FSMContext):
    summary, total = cart_summary(q.from_user.id)
    if total <= 0:
        await q.answer("Savatcha bo'sh", show_alert=True)
        return
    await state.set_state(Checkout.name)
    await q.message.answer("Buyurtma uchun ismingizni yozing:")
    await q.answer()

@dp.message(Checkout.name)
async def get_name(m: Message, state: FSMContext):
    await state.update_data(customer=m.text.strip())
    await state.set_state(Checkout.phone)
    kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True)]], resize_keyboard=True, one_time_keyboard=True)
    await m.answer("Telefon raqamingizni yuboring yoki yozing:", reply_markup=kb)

@dp.message(Checkout.phone)
async def get_phone(m: Message, state: FSMContext):
    phone = m.contact.phone_number if m.contact else m.text.strip()
    await state.update_data(phone=phone)
    await state.set_state(Checkout.address)
    await m.answer("Yetkazib berish manzilingizni to'liq yozing:", reply_markup=main_kb())

@dp.message(Checkout.address)
async def get_address(m: Message, state: FSMContext):
    await state.update_data(address=m.text.strip())
    await state.set_state(Checkout.landmark)
    await m.answer("Mo'ljalni yozing (bo'lmasa '-' deb yuboring):")

@dp.message(Checkout.landmark)
async def get_landmark(m: Message, state: FSMContext):
    await state.update_data(landmark=m.text.strip())
    await state.set_state(Checkout.note)
    await m.answer("Qo'shimcha izoh bormi? Bo'lmasa '-' deb yuboring:")

@dp.message(Checkout.note)
async def get_note(m: Message, state: FSMContext):
    data = await state.update_data(note=m.text.strip())
    data = await state.get_data()
    summary, total = cart_summary(m.from_user.id)
    if total <= 0:
        await state.clear()
        await m.answer("Savatcha bo'sh. Menyudan mahsulot tanlang.", reply_markup=main_kb())
        return
    with sqlite3.connect(DB) as c:
        cur = c.execute("""INSERT INTO orders
        (user_id,customer,phone,address,landmark,note,items,total,status,created)
        VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (m.from_user.id, data["customer"], data["phone"], data["address"], data["landmark"],
         data["note"], summary, total, "Yangi", datetime.now().isoformat(timespec="minutes")))
        oid = cur.lastrowid
    admin_msg = (f"🆕 <b>YANGI BUYURTMA #{oid}</b>\n\n{summary}\n\n"
                 f"<b>Jami: {price_text(total)} so'm</b>\nDostavka: mijoz haydovchiga alohida to'laydi.\n\n"
                 f"👤 {data['customer']}\n☎️ {data['phone']}\n📍 {data['address']}\n"
                 f"Mo'ljal: {data['landmark']}\nIzoh: {data['note']}\n"
                 f"Telegram ID: <code>{m.from_user.id}</code>")
    admin_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Qabul qilish", callback_data=f"status:{oid}:Qabul qilindi"),
         InlineKeyboardButton(text="❌ Rad etish", callback_data=f"status:{oid}:Rad etildi")],
        [InlineKeyboardButton(text="🍳 Tayyorlanmoqda", callback_data=f"status:{oid}:Tayyorlanmoqda"),
         InlineKeyboardButton(text="🚕 Taksiga berildi", callback_data=f"status:{oid}:Taksiga berildi")],
        [InlineKeyboardButton(text="📦 Yetkazildi", callback_data=f"status:{oid}:Yetkazildi")]
    ])
    try:
        await bot.send_message(ADMIN_ID, admin_msg, reply_markup=admin_kb)
    except Exception:
        await m.answer("Buyurtma saqlandi, lekin adminga xabar yuborilmadi. Admin ID sozlamasini tekshirish kerak.")
        await state.clear()
        return
    carts[m.from_user.id] = {}
    await m.answer(f"✅ Buyurtmangiz #{oid} qabul uchun yuborildi!\nJami: {price_text(total)} so'm.\nDostavka haqini haydovchiga alohida to'laysiz.", reply_markup=main_kb())
    await state.clear()

@dp.callback_query(F.data.startswith("status:"))
async def set_status(q: CallbackQuery):
    if q.from_user.id != ADMIN_ID:
        await q.answer("Bu amal faqat admin uchun.", show_alert=True)
        return
    _, oid, status = q.data.split(":", 2)
    with sqlite3.connect(DB) as c:
        row = c.execute("SELECT user_id FROM orders WHERE id=?", (int(oid),)).fetchone()
        if not row:
            await q.answer("Buyurtma topilmadi", show_alert=True)
            return
        c.execute("UPDATE orders SET status=? WHERE id=?", (status, int(oid)))
    await bot.send_message(row[0], f"🌸 Buyurtmangiz #{oid} holati: <b>{status}</b>")
    await q.answer("Holat yangilandi")

@dp.message(F.text == "📦 Buyurtmalarim")
async def my_orders(m: Message):
    with sqlite3.connect(DB) as c:
        rows = c.execute("SELECT id,total,status,created FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 10", (m.from_user.id,)).fetchall()
    if not rows:
        await m.answer("Hozircha buyurtmalaringiz yo'q.")
        return
    text = "📦 <b>BUYURTMALARIM</b>\n" + "\n".join([f"#{r[0]} — {price_text(r[1])} so'm — {r[2]} ({r[3]})" for r in rows])
    await m.answer(text)

@dp.message(F.text == "☎️ Operator")
async def operator(m: Message):
    await m.answer("Operator bilan bog'lanish uchun shu chatga xabar yozing. Admin bilan bog'lanishingiz uchun buyurtma raqamingizni ham yuboring.")

async def main():
    db_init()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
