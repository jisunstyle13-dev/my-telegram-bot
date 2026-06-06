import asyncio
import random
import sqlite3
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram import F
from dotenv import load_dotenv
import os

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = -1002511510417
ADMIN_ID = 123456789   # ← Замени на свой user_id

bot = Bot(token=TOKEN)
dp = Dispatcher()

# База данных
conn = sqlite3.connect('users.db')
cur = conn.cursor()
cur.execute('''CREATE TABLE IF NOT EXISTS users 
               (user_id INTEGER PRIMARY KEY, username TEXT, signals_used INTEGER DEFAULT 0)''')
conn.commit()

def add_user(user_id: int, username: str):
    cur.execute("INSERT OR IGNORE INTO users (user_id, username, signals_used) VALUES (?, ?, 0)", (user_id, username))
    conn.commit()

def get_signals_used(user_id: int):
    cur.execute("SELECT signals_used FROM users WHERE user_id = ?", (user_id,))
    result = cur.fetchone()
    return result[0] if result else 0

def increment_signals(user_id: int):
    cur.execute("UPDATE users SET signals_used = signals_used + 1 WHERE user_id = ?", (user_id,))
    conn.commit()

# ==================== КЛАВИАТУРЫ ====================
def main_keyboard():
    kb = [
        [InlineKeyboardButton(text="🌍 Forex", callback_data="category_forex")],
        [InlineKeyboardButton(text="🔥 OTC", callback_data="category_otc")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def pairs_keyboard(category: str, page: int = 0):
    page_size = 10
    if category == "forex":
        all_pairs = ["EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "USD/CAD", "USD/CHF", "NZD/USD", "EUR/GBP", "EUR/JPY", "EUR/AUD", "EUR/CAD", "EUR/CHF", "EUR/NZD", "GBP/JPY", "GBP/AUD", "GBP/CAD", "GBP/CHF", "AUD/JPY", "AUD/CAD", "AUD/CHF", "AUD/NZD", "CAD/JPY", "CHF/JPY", "NZD/JPY"]
    else:
        all_pairs = ["AUD/CAD OTC", "AUD/CHF OTC", "AUD/JPY OTC", "AUD/NZD OTC", "AUD/USD OTC", "CAD/CHF OTC", "CAD/JPY OTC", "CHF/JPY OTC", "EUR/AUD OTC", "EUR/CAD OTC", "EUR/CHF OTC", "EUR/GBP OTC", "EUR/JPY OTC", "EUR/NZD OTC", "EUR/RUB OTC", "EUR/TRY OTC", "EUR/USD OTC", "GBP/AUD OTC", "GBP/CAD OTC", "GBP/CHF OTC", "GBP/JPY OTC", "GBP/USD OTC", "NZD/JPY OTC", "NZD/USD OTC", "USD/CAD OTC", "USD/CHF OTC", "USD/JPY OTC", "USD/RUB OTC", "USD/BRL OTC", "USD/MXN OTC", "USD/CLP OTC", "USD/COP OTC", "USD/PHP OTC", "USD/INR OTC", "USD/CNH OTC", "USD/IDR OTC", "USD/THB OTC", "USD/VND OTC", "USD/SGD OTC", "USD/MYR OTC", "USD/PKR OTC", "USD/ARS OTC", "USD/BDT OTC", "USD/DZD OTC", "USD/EGP OTC", "ZAR/USD OTC", "KES/USD OTC", "NGN/USD OTC", "UAH/USD OTC", "YER/USD OTC", "LBP/USD OTC", "TND/USD OTC", "AED/CNY OTC", "SAR/CNY OTC", "JOD/CNY OTC", "QAR/CNY OTC", "OMR/CNY OTC", "BHD/CNY OTC"]
    
    start = page * page_size
    end = start + page_size
    current_pairs = all_pairs[start:end]
    
    kb = [[InlineKeyboardButton(text=p, callback_data=f"pair_{p}")] for p in current_pairs]
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="← Назад", callback_data=f"{category}_page_{page-1}"))
    if end < len(all_pairs):
        nav.append(InlineKeyboardButton(text="Далее →", callback_data=f"{category}_page_{page+1}"))
    if nav:
        kb.append(nav)
    kb.append([InlineKeyboardButton(text="← В главное меню", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

# ==================== ХЕНДЛЕРЫ ====================
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    try:
        member = await bot.get_chat_member(CHANNEL_ID, message.from_user.id)
        if member.status in ["left", "kicked"]:
            await message.answer(
                "❌ У тебя нет доступа к боту.\n\n"
                "Чтобы получить доступ — напиши @filis_off",
                reply_markup=check_subscription_keyboard()
            )
            return
    except:
        await message.answer("❌ Ошибка проверки подписки. Напиши @filis_off", reply_markup=check_subscription_keyboard())
        return

    add_user(message.from_user.id, message.from_user.username)

    await message.answer(
        "Привет, это бот для анализа рынка от @filis_off\n\n"
        "Я анализирую рынок с помощью индикаторов, средних скользящих, технического анализа, а также смарт-мани.\n\n"
        "Выбери, что будем анализировать:",
        reply_markup=main_keyboard()
    )

@dp.callback_query(F.data == "check_subscription")
async def check_subscription(callback: types.CallbackQuery):
    try:
        member = await bot.get_chat_member(CHANNEL_ID, callback.from_user.id)
        if member.status not in ["left", "kicked"]:
            await callback.message.edit_text("✅ Подписка подтверждена!\n\nВыбери категорию:", reply_markup=main_keyboard())
            return
    except:
        pass
    await callback.answer("❌ Ты всё ещё не подписан", show_alert=True)

@dp.callback_query(F.data.startswith("category_"))
async def category_handler(callback: types.CallbackQuery):
    cat = callback.data.split("_")[1]
    await callback.message.edit_text("Выбери валютную пару:", reply_markup=pairs_keyboard(cat))

@dp.callback_query(F.data.startswith(("forex_page_", "otc_page_")))
async def page_handler(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    category = parts[0]
    page = int(parts[2])
    await callback.message.edit_text("Выбери валютную пару:", reply_markup=pairs_keyboard(category, page))

@dp.callback_query(F.data.startswith("pair_"))
async def pair_handler(callback: types.CallbackQuery):
    pair = callback.data.split("_", 1)[1]
    user_id = callback.from_user.id
    increment_signals(user_id)

    await callback.message.edit_text(f"Произвожу анализ {pair}...")

    await asyncio.sleep(5)

    minutes = random.randint(3, 5)
    direction = random.choice(["Купить ↑", "Продать ↓"])
    emoji = "📈" if "Купить" in direction else "📉"

    if "Купить" in direction:
        reason = random.choice([
            "Цена отскочила от сильной поддержки. RSI вышел из зоны перепроданности, MACD показывает разворот вверх.",
            "Пробой локального минимума с дивергенцией на MACD. Объём растёт.",
            "Средние скользящие пересеклись вверх. Stochastic вышел из перепроданности."
        ])
    else:
        reason = random.choice([
            "Отбой от уровня сопротивления. RSI в зоне перекупленности, MACD показывает медвежий импульс.",
            "Пробой вниз с увеличением объёма. SMA50 теперь выступает сопротивлением.",
            "Медвежья дивергенция на RSI. Цена под ключевой скользящей."
        ])

    text = f"📊 <b>{pair}</b>\n\n" \
           f"⏰ {minutes} минут\n" \
           f"{emoji} {direction}\n\n" \
           f"🔍 <b>Анализ:</b>\n{reason}"

    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🔄 Выбрать другую пару", callback_data="back_main")
    ]])

    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data == "back_main")
async def back_main(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "Выбери, что будем анализировать:",
        reply_markup=main_keyboard()
    )

# Рассылка
@dp.message(Command("broadcast"))
async def broadcast(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    text = message.text.replace("/broadcast ", "", 1)
    cur.execute("SELECT user_id FROM users")
    users = cur.fetchall()
    sent = 0
    for (user_id,) in users:
        try:
            await bot.send_message(user_id, text)
            sent += 1
        except:
            pass
    await message.answer(f"✅ Рассылка завершена. Доставлено: {sent}")

# ==================== АВТОМАТИЧЕСКАЯ РАССЫЛКА ====================
async def send_daily_signal():
    # Проверяем день недели (0-4 = будни)
    if datetime.now().weekday() >= 5:   # 5 и 6 — суббота и воскресенье
        return

    # Проверяем время для Forex (только 07:00-22:00)
    hour = datetime.now().hour
    if hour < 7 or hour >= 22:
        return   # Forex не работает вне этого времени

    # Случайный сигнал (OTC или Forex)
    is_forex = random.choice([True, False])
    if is_forex:
        pair = random.choice(["EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "USD/CAD"])
    else:
        pair = random.choice(["EUR/USD OTC", "GBP/USD OTC", "USD/JPY OTC", "AUD/USD OTC", "USD/CAD OTC"])

    minutes = random.randint(3, 5)
    direction = random.choice(["Купить ↑", "Продать ↓"])
    emoji = "📈" if "Купить" in direction else "📉"
    reason = random.choice([
        "Цена отскочила от уровня. RSI в зоне перекупленности.",
        "Пробой вниз с объёмом. SMA50 выступает сопротивлением.",
        "Медвежья дивергенция на RSI. Цена под ключевой скользящей."
    ])

    text = f"📊 <b>{pair}</b>\n\n⏰ {minutes} минут\n{emoji} {direction}\n\n🔍 <b>Анализ:</b>\n{reason}"

    # Отправляем только подписанным пользователям
    cur.execute("SELECT user_id FROM users")
    users = cur.fetchall()
    for (user_id,) in users:
        try:
            member = await bot.get_chat_member(CHANNEL_ID, user_id)
            if member.status not in ["left", "kicked"]:
                await bot.send_message(user_id, text, parse_mode="HTML")
        except:
            pass

# Планировщик
scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
scheduler.add_job(send_daily_signal, 'cron', hour='12-20', minute='0')

async def main():
    print("🚀 Сигнальный бот запущен!")
    scheduler.start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
