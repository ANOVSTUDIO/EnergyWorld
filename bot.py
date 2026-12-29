# bot.py — Minecraft Telegram Bot + RCON (без mcrcon, БД в /app/data)
import asyncio
import json
import os
import random
import socket
import sqlite3
import struct
from datetime import datetime, timedelta
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

# ─────────────────────── НАСТРОЙКИ ───────────────────────
BOT_TOKEN = "8764208328:AAEDOJzJ5b8DnA2lHMgMZbONvy_pQEfsDHg"
RCON_HOST = "65.108.18.7"
RCON_PORT = 25922
RCON_PASSWORD = "gJ13SVmJyx"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data" if Path("/app").exists() else BASE_DIR))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = str(DATA_DIR / "bot.db")
# ──────────────────────────────────────────────────────────

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# ─────────────────────── БАЗА ───────────────────────
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                tg_id INTEGER PRIMARY KEY,
                mc_nick TEXT,
                coins INTEGER DEFAULT 0,
                last_daily TEXT,
                last_game TEXT,
                vault TEXT DEFAULT '[]'
            )
        """)
        conn.commit()

def get_user(tg_id):
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    if not row:
        with db() as conn:
            conn.execute("INSERT INTO users (tg_id) VALUES (?)", (tg_id,))
            conn.commit()
        return get_user(tg_id)
    return dict(row)

def update_user(tg_id, **kw):
    if not kw:
        return
    fields = ", ".join(f"{k}=?" for k in kw)
    with db() as conn:
        conn.execute(f"UPDATE users SET {fields} WHERE tg_id=?", (*kw.values(), tg_id))
        conn.commit()

# ─────────────────────── RCON (встроенный socket, без mcrcon) ───────────────────────
def _rcon_pack(req_id: int, pkt_type: int, payload: str) -> bytes:
    data = struct.pack("<ii", req_id, pkt_type) + payload.encode("utf-8") + b"\x00\x00"
    return struct.pack("<i", len(data)) + data

def _rcon_recv(sock: socket.socket):
    raw_len = b""
    while len(raw_len) < 4:
        chunk = sock.recv(4 - len(raw_len))
        if not chunk:
            return -1, 0, ""
        raw_len += chunk
    length = struct.unpack("<i", raw_len)[0]
    data = b""
    while len(data) < length:
        chunk = sock.recv(length - len(data))
        if not chunk:
            break
        data += chunk
    if len(data) < 8:
        return -1, 0, ""
    req_id, pkt_type = struct.unpack("<ii", data[:8])
    body = data[8:]
    while body.endswith(b"\x00"):
        body = body[:-1]
    return req_id, pkt_type, body.decode("utf-8", errors="ignore")

def _rcon_sync(cmd: str) -> str:
    try:
        with socket.create_connection((RCON_HOST, RCON_PORT), timeout=5) as sock:
            sock.settimeout(3)
            # Авторизация
            sock.sendall(_rcon_pack(1, 3, RCON_PASSWORD))
            auth_ok = False
            for _ in range(5):
                rid, ptype, _ = _rcon_recv(sock)
                if rid == -1:
                    print("[RCON] Auth failed (id=-1)")
                    return ""
                if rid == 1 and ptype == 2:
                    auth_ok = True
                    break
                if rid == 1 and ptype == 0:
                    # некоторые сервера сначала шлют пустой пакет
                    continue
            if not auth_ok:
                print("[RCON] Auth failed (no auth response)")
                return ""

            # Команда
            sock.sendall(_rcon_pack(2, 2, cmd))
            result = ""
            for _ in range(5):
                try:
                    rid, ptype, body = _rcon_recv(sock)
                except socket.timeout:
                    break
                if rid == -1:
                    break
                if rid == 2:
                    if body:
                        result += body
                    # для give/xp обычно один ответ; если пришёл пустой — выходим
                    if ptype == 0:
                        # подождём ещё чуть-чуть на случай фрагмента
                        sock.settimeout(0.2)
                        try:
                            rid2, ptype2, body2 = _rcon_recv(sock)
                            if rid2 == 2 and body2:
                                result += body2
                        except Exception:
                            pass
                        break
            return result
    except Exception as e:
        print(f"[RCON ERROR] {e}")
        return ""

async def rcon(cmd: str) -> str:
    return await asyncio.to_thread(_rcon_sync, cmd)

# ─────────────────────── НАГРАДЫ ───────────────────────
DAILY_REWARDS = [
    {"type": "item", "item": "minecraft:diamond", "amount": 3, "label": "💎 3 алмаза"},
    {"type": "item", "item": "minecraft:iron_ingot", "amount": 16, "label": "🔩 16 железа"},
    {"type": "item", "item": "minecraft:golden_apple", "amount": 2, "label": "🍎 2 золотых яблока"},
    {"type": "xp", "points": 500, "label": "✨ 500 XP"},
    {"type": "coins", "amount": 50, "label": "🪙 50 монет"},
]

CASE_REWARDS = [
    {"type": "item", "item": "minecraft:netherite_scrap", "amount": 1, "label": "🔥 Незеритовый обломок", "weight": 5},
    {"type": "item", "item": "minecraft:diamond", "amount": 10, "label": "💎 10 алмазов", "weight": 20},
    {"type": "item", "item": "minecraft:emerald", "amount": 32, "label": "🟢 32 изумруда", "weight": 15},
    {"type": "xp", "points": 2000, "label": "✨ 2000 XP", "weight": 30},
    {"type": "coins", "amount": 200, "label": "🪙 200 монет", "weight": 30},
]

def pick_weighted(items):
    total = sum(i.get("weight", 1) for i in items)
    r = random.uniform(0, total)
    upto = 0
    for it in items:
        w = it.get("weight", 1)
        if upto + w >= r:
            return it
        upto += w
    return items[-1]

def vault_add(tg_id, reward):
    u = get_user(tg_id)
    vault = json.loads(u["vault"] or "[]")
    vault.append(reward)
    update_user(tg_id, vault=json.dumps(vault, ensure_ascii=False))

# ─────────────────────── КНОПКИ ───────────────────────
def main_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎁 Ежедневный сундук", callback_data="daily")],
        [InlineKeyboardButton(text="🎲 Мини-игра", callback_data="game")],
        [InlineKeyboardButton(text="📦 Кейс (50 🪙)", callback_data="case")],
        [InlineKeyboardButton(text="🏆 Сокровищница", callback_data="vault")],
        [InlineKeyboardButton(text="🔗 Привязать ник", callback_data="link")],
        [InlineKeyboardButton(text="💰 Баланс", callback_data="balance")],
    ])

def back_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 В меню", callback_data="back")]
    ])

def vault_kb(count):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📥 Забрать всё ({count})", callback_data="claim")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="back")],
    ])

# ─────────────────────── ХЕНДЛЕРЫ ───────────────────────
class NickState(StatesGroup):
    waiting = State()

@dp.message(Command("start"))
async def start(m: Message):
    get_user(m.from_user.id)
    await m.answer(
        "🏴‍☠️ *Сокровищница* открыта!\n\n"
        "Привяжи ник, забирай награды и получай их в Minecraft.",
        reply_markup=main_kb(),
        parse_mode="Markdown",
    )

@dp.callback_query(F.data == "link")
async def link(c: CallbackQuery, state: FSMContext):
    await c.message.answer("Введи Minecraft-ник (латиница, до 16 символов):")
    await state.set_state(NickState.waiting)
    await c.answer()

@dp.message(NickState.waiting)
async def link_done(m: Message, state: FSMContext):
    nick = (m.text or "").strip()
    if not nick.isascii() or len(nick) > 16:
        await m.answer("❌ Только латиница, до 16 символов. Попробуй ещё.")
        return
    update_user(m.from_user.id, mc_nick=nick)
    await state.clear()
    await m.answer(f"✅ Ник *{nick}* привязан!", reply_markup=main_kb(), parse_mode="Markdown")

@dp.callback_query(F.data == "balance")
async def balance(c: CallbackQuery):
    u = get_user(c.from_user.id)
    await c.message.answer(
        f"🪙 Монеты: *{u['coins']}*\n🎮 Ник: *{u['mc_nick'] or 'не привязан'}*",
        reply_markup=back_kb(),
        parse_mode="Markdown",
    )
    await c.answer()

@dp.callback_query(F.data == "daily")
async def daily(c: CallbackQuery):
    u = get_user(c.from_user.id)
    now = datetime.now()
    last = datetime.fromisoformat(u["last_daily"]) if u["last_daily"] else None
    if last and now - last < timedelta(hours=24):
        left = timedelta(hours=24) - (now - last)
        h, rem = divmod(int(left.total_seconds()), 3600)
        await c.message.answer(
            f"⏳ Сундук через *{h}ч {rem//60}м*.",
            reply_markup=back_kb(),
            parse_mode="Markdown",
        )
        await c.answer()
        return
    reward = pick_weighted(DAILY_REWARDS)
    update_user(c.from_user.id, last_daily=now.isoformat())
    vault_add(c.from_user.id, reward)
    await c.message.answer(
        f"🎁 Выпало: *{reward['label']}*\n→ в Сокровищницу.",
        reply_markup=back_kb(),
        parse_mode="Markdown",
    )
    await c.answer()

@dp.callback_query(F.data == "game")
async def game(c: CallbackQuery):
    u = get_user(c.from_user.id)
    now = datetime.now()
    last = datetime.fromisoformat(u["last_game"]) if u["last_game"] else None
    if last and now - last < timedelta(minutes=10):
        left = timedelta(minutes=10) - (now - last)
        await c.message.answer(
            f"⏳ Через *{int(left.total_seconds())} сек.*",
            reply_markup=back_kb(),
            parse_mode="Markdown",
        )
        await c.answer()
        return
    update_user(c.from_user.id, last_game=now.isoformat())
    if random.random() < 0.5:
        vault_add(c.from_user.id, {"type": "coins", "amount": 30, "label": "🪙 30 монет"})
        await c.message.answer(
            "🎲 *Победа!* 🪙 30 монет → в Сокровищницу.",
            reply_markup=back_kb(),
            parse_mode="Markdown",
        )
    else:
        await c.message.answer("🎲 Мимо. Через 10 минут снова.", reply_markup=back_kb())
    await c.answer()

@dp.callback_query(F.data == "case")
async def case(c: CallbackQuery):
    u = get_user(c.from_user.id)
    if u["coins"] < 50:
        await c.message.answer("❌ Нужно 50 🪙.", reply_markup=back_kb())
        await c.answer()
        return
    reward = pick_weighted(CASE_REWARDS)
    update_user(c.from_user.id, coins=u["coins"] - 50)
    vault_add(c.from_user.id, reward)
    await c.message.answer(
        f"📦 Выпало: *{reward['label']}*\n→ в Сокровищницу.",
        reply_markup=back_kb(),
        parse_mode="Markdown",
    )
    await c.answer()

@dp.callback_query(F.data == "vault")
async def vault(c: CallbackQuery):
    u = get_user(c.from_user.id)
    items = json.loads(u["vault"] or "[]")
    if not items:
        await c.message.answer("🏆 Сокровищница пуста.", reply_markup=back_kb())
        await c.answer()
        return
    lines = ["🏆 *Сокровищница*\n"] + [f"{i}. {it['label']}" for i, it in enumerate(items, 1)]
    await c.message.answer(
        "\n".join(lines),
        reply_markup=vault_kb(len(items)),
        parse_mode="Markdown",
    )
    await c.answer()

@dp.callback_query(F.data == "claim")
async def claim(c: CallbackQuery):
    u = get_user(c.from_user.id)
    if not u["mc_nick"]:
        await c.message.answer("❌ Сначала привяжи ник!", reply_markup=back_kb())
        await c.answer()
        return
    items = json.loads(u["vault"] or "[]")
    if not items:
        await c.message.answer("Пусто.", reply_markup=back_kb())
        await c.answer()
        return
    lines = ["📦 *Выдано в Minecraft:*"]
    coins_add = 0
    for r in items:
        if r["type"] == "item":
            await rcon(f"give {u['mc_nick']} {r['item']} {r['amount']}")
            lines.append(f"✅ {r['label']}")
        elif r["type"] == "xp":
            await rcon(f"xp add {u['mc_nick']} {r['points']} points")
            lines.append(f"✅ {r['label']}")
        else:
            coins_add += r["amount"]
            lines.append(f"🪙 {r['label']} (осталось в боте)")
    update_user(c.from_user.id, vault="[]", coins=u["coins"] + coins_add)
    await c.message.answer(
        "\n".join(lines),
        reply_markup=back_kb(),
        parse_mode="Markdown",
    )
    await c.answer()

@dp.callback_query(F.data == "back")
async def back(c: CallbackQuery):
    await c.message.edit_text("🏴‍☠️ Главное меню:", reply_markup=main_kb())
    await c.answer()

# ─────────────────────── ЗАПУСК ───────────────────────
async def main():
    init_db()
    print(f"[DB] Файл базы: {DB_PATH}")
    print("[BOT] Запуск polling...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())