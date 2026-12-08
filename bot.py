import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID_RAW = os.getenv("ADMIN_ID")
ADMIN_ID = int(ADMIN_ID_RAW) if ADMIN_ID_RAW else None
PAYMENT_INSTRUCTIONS = os.getenv(
    "PAYMENT_INSTRUCTIONS",
    "សូមទាក់ទង Admin ដើម្បីទទួលបានព័ត៌មានបង់ប្រាក់ ABA / KHQR។"
)

if not BOT_TOKEN or not ADMIN_ID:
    raise RuntimeError("Please set BOT_TOKEN and ADMIN_ID in Render environment variables.")

logging.basicConfig(level=logging.INFO)

bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

PRICES = {
    50: 0.55,
    100: 1.00,
    150: 1.50,
    200: 2.00,
    300: 3.00,
    400: 4.00,
    500: 5.00,
    600: 6.00,
    700: 7.00,
    800: 8.00,
    900: 9.00,
    1000: 10.00,
    2000: 20.00,
    5000: 50.00,
}

class OrderForm(StatesGroup):
    roblox_username = State()
    confirm = State()

def main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💎 ទិញ ROBUX", callback_data="buy")],
        [InlineKeyboardButton(text="👤 គណនី", callback_data="account"),
         InlineKeyboardButton(text="📦 ការបញ្ជាទិញ", callback_data="orders")],
        [InlineKeyboardButton(text="📖 របៀបទិញ", callback_data="guide"),
         InlineKeyboardButton(text="💬 ទាក់ទង ADMIN", callback_data="admin")],
        [InlineKeyboardButton(text="🌐 Channel", url=os.getenv("CHANNEL_URL", "https://t.me/"))],
    ])

def price_keyboard():
    rows, row = [], []
    for amount, price in PRICES.items():
        row.append(InlineKeyboardButton(
            text=f"{amount:,} R$ - ${price:.2f}",
            callback_data=f"select:{amount}"
        ))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="⬅️ ត្រឡប់ក្រោយ", callback_data="home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def admin_order_keyboard(order_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ ទទួលការបញ្ជាទិញ", callback_data=f"approve:{order_id}"),
            InlineKeyboardButton(text="❌ បដិសេធ", callback_data=f"reject:{order_id}")
        ]
    ])

@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "សូមស្វាគមន៍មកកាន់ <b>SASUKE STORE</b> 💎\n"
        "ហាងលក់ ROBUX — សូមជ្រើសរើសសេវាកម្មខាងក្រោម៖",
        reply_markup=main_keyboard()
    )

@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("បានបោះបង់ការបញ្ជាទិញ។", reply_markup=main_keyboard())

@dp.callback_query(F.data == "home")
async def home(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("🏠 <b>SASUKE STORE</b>\nសូមជ្រើសរើស៖", reply_markup=main_keyboard())
    await call.answer()

@dp.callback_query(F.data == "buy")
async def buy(call: CallbackQuery):
    await call.message.edit_text(
        "💎 <b>ជ្រើសរើសចំនួន ROBUX</b>\nតម្លៃគិតជា USD៖",
        reply_markup=price_keyboard()
    )
    await call.answer()

@dp.callback_query(F.data.startswith("select:"))
async def select_amount(call: CallbackQuery, state: FSMContext):
    amount = int(call.data.split(":")[1])
    await state.update_data(amount=amount, price=PRICES[amount])
    await state.set_state(OrderForm.roblox_username)
    await call.message.answer(
        f"អ្នកបានជ្រើសរើស <b>{amount:,} ROBUX</b> តម្លៃ <b>${PRICES[amount]:.2f}</b>។\n"
        "សូមផ្ញើ Roblox Username របស់អ្នក (កុំផ្ញើ Password)។"
    )
    await call.answer()

@dp.message(OrderForm.roblox_username)
async def get_username(message: Message, state: FSMContext):
    username = (message.text or "").strip()
    if not username or len(username) > 32 or " " in username:
        await message.answer("Username មិនត្រឹមត្រូវទេ។ សូមផ្ញើ Roblox Username ម្តងទៀត។")
        return
    await state.update_data(username=username)
    data = await state.get_data()
    await state.set_state(OrderForm.confirm)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ បញ្ជាក់ការបញ្ជាទិញ", callback_data="confirm_order")],
        [InlineKeyboardButton(text="❌ បោះបង់", callback_data="cancel_order")]
    ])
    await message.answer(
        f"📋 <b>ពិនិត្យការបញ្ជាទិញ</b>\n"
        f"Roblox Username: <code>{username}</code>\n"
        f"ចំនួន: <b>{data['amount']:,} ROBUX</b>\n"
        f"តម្លៃ: <b>${data['price']:.2f}</b>\n\n"
        f"ចុចបញ្ជាក់ដើម្បីផ្ញើទៅ Admin។",
        reply_markup=kb
    )

@dp.callback_query(F.data == "confirm_order", OrderForm.confirm)
async def confirm_order(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    order_id = call.from_user.id * 100000 + (call.message.message_id % 100000)
    order_text = (
        f"🛒 <b>ការបញ្ជាទិញថ្មី #{order_id}</b>\n"
        f"អតិថិជន: {call.from_user.full_name}\n"
        f"Telegram ID: <code>{call.from_user.id}</code>\n"
        f"Roblox Username: <code>{data['username']}</code>\n"
        f"ចំនួន: <b>{data['amount']:,} ROBUX</b>\n"
        f"តម្លៃ: <b>${data['price']:.2f}</b>\n"
        f"ស្ថានភាព: កំពុងរង់ចាំ Admin"
    )
    await bot.send_message(ADMIN_ID, order_text, reply_markup=admin_order_keyboard(order_id))
    await call.message.edit_text(
        "✅ បានផ្ញើការបញ្ជាទិញទៅ Admin ហើយ!\n\n"
        f"{PAYMENT_INSTRUCTIONS}\n\n"
        "សូមរង់ចាំ Admin ទាក់ទងមកអ្នក។"
    )
    await state.clear()
    await call.answer("បានផ្ញើការបញ្ជាទិញ!")

@dp.callback_query(F.data == "cancel_order")
async def cancel_order(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("បានបោះបង់ការបញ្ជាទិញ។", reply_markup=main_keyboard())
    await call.answer()

@dp.callback_query(F.data == "account")
async def account(call: CallbackQuery):
    await call.message.answer(
        f"👤 <b>គណនីរបស់អ្នក</b>\n"
        f"ឈ្មោះ: {call.from_user.full_name}\n"
        f"Telegram ID: <code>{call.from_user.id}</code>"
    )
    await call.answer()

@dp.callback_query(F.data == "orders")
async def orders(call: CallbackQuery):
    await call.message.answer("📦 ប្រវត្តិការបញ្ជាទិញនឹងត្រូវបានបន្ថែមក្នុងជំហានបន្ទាប់។")
    await call.answer()

@dp.callback_query(F.data == "guide")
async def guide(call: CallbackQuery):
    await call.message.answer(
        "📖 <b>របៀបទិញ</b>\n"
        "1. ចុច «ទិញ ROBUX»\n"
        "2. ជ្រើសរើសចំនួន ROBUX\n"
        "3. បញ្ចូល Roblox Username\n"
        "4. ពិនិត្យ និងបញ្ជាក់ការបញ្ជាទិញ\n"
        "5. រង់ចាំ Admin ទាក់ទង និងបញ្ជាក់ការទូទាត់\n\n"
        "⚠️ កុំផ្ញើ Roblox Password ឬ OTP ឲ្យនរណាម្នាក់។"
    )
    await call.answer()

@dp.callback_query(F.data == "admin")
async def contact_admin(call: CallbackQuery):
    await call.message.answer(f"💬 ទាក់ទង Admin: <code>{ADMIN_ID}</code>")
    await call.answer()

@dp.callback_query(F.data.startswith("approve:"))
async def approve(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        await call.answer("មិនមានសិទ្ធិទេ។", show_alert=True)
        return
    order_id = call.data.split(":")[1]
    await call.message.edit_text(call.message.text + "\n\n✅ <b>Admin បានទទួលការបញ្ជាទិញ</b>")
    await call.answer("បានបញ្ជាក់!")

@dp.callback_query(F.data.startswith("reject:"))
async def reject(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        await call.answer("មិនមានសិទ្ធិទេ។", show_alert=True)
        return
    await call.message.edit_text(call.message.text + "\n\n❌ <b>Admin បានបដិសេធ</b>")
    await call.answer("បានបដិសេធ!")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
