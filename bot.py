# ENERGY WORLD • SHOP + CASES + CASINO + ADMIN
import asyncio, html, io, json, os, random, re, socket, sqlite3, struct
from datetime import datetime, date, timedelta
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    Message, CallbackQuery, BufferedInputFile, InputMediaPhoto,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton
)
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_OK = True
except Exception as e:
    print("[WARN] Pillow:", e); PIL_OK = False

BOT_TOKEN = "8764208328:AAEDOJzJ5b8DnA2lHMgMZbONvy_pQEfsDHg"
RCON_HOST, RCON_PORT, RCON_PASSWORD = "65.108.18.7", 25922, "gJ13SVmJyx"
CHANNEL, CHANNEL_URL = "enworu", "https://t.me/enworu"
APP_LINK = "t.me/energyworld_app"
SITE, SERVER = "www.enwo.ru", "mc.enwo.ru"
ADMIN_IDS = {7243299109}

BASE = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data" if Path("/app").exists() else BASE))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = str(DATA_DIR / "bot.db")

bot = Bot(BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
BOT_USERNAME = "EnergyWorldBot"

KITS = ["default", "iskra", "zoloto", "shlak", "platina", "titan", "legenda"]
DC_KEYS = ["free", "coin", "energy", "cosmetics", "grief"]

DEF_SETTINGS = {
    "daily_base": 50, "case_common": 50, "case_epic": 150, "case_legend": 500,
    "channel_bonus": 150, "channel_item": "minecraft:diamond", "channel_amt": 3,
    "mines_tnt": 3, "boss_turns": 5, "quiz_reward": 50,
    "announce_rcon": 1, "maintenance": 0
}
DEF_DAILY_POOL = [
    {"type": "coins", "amount": 50, "label": "🪙 50 монет"},
    {"type": "eco", "amount": 500, "label": "🪙 500 серверных монет"},
    {"type": "p", "amount": 100, "label": "⚡ 100 энергиков"},
]
DEF_CASES = {
    "common": [
        {"type": "eco", "amount": 500, "label": "🪙 500 монет сервера", "w": 25},
        {"type": "eco", "amount": 1000, "label": "🪙 1000 монет сервера", "w": 15},
        {"type": "p", "amount": 100, "label": "⚡ 100 энергиков", "w": 20},
        {"type": "p", "amount": 250, "label": "⚡ 250 энергиков", "w": 10},
        {"type": "kit", "kit": "default", "label": "🎒 Кит default", "w": 15},
        {"type": "kit", "kit": "iskra", "label": "🎒 Кит iskra", "w": 10},
        {"type": "dc", "key": "free", "amount": 1, "label": "🔑 Ключ free", "w": 5},
    ],
    "epic": [
        {"type": "eco", "amount": 5000, "label": "🪙 5000 монет", "w": 20},
        {"type": "eco", "amount": 10000, "label": "🪙 10 000 монет", "w": 10},
        {"type": "p", "amount": 500, "label": "⚡ 500 энергиков", "w": 20},
        {"type": "p", "amount": 1000, "label": "⚡ 1000 энергиков", "w": 15},
        {"type": "kit", "kit": "zoloto", "label": "🎒 Кит zoloto", "w": 10},
        {"type": "kit", "kit": "shlak", "label": "🎒 Кит shlak", "w": 8},
        {"type": "kit", "kit": "platina", "label": "🎒 Кит platina", "w": 7},
        {"type": "dc", "key": "coin", "amount": 1, "label": "🔑 Ключ coin", "w": 7},
        {"type": "dc", "key": "energy", "amount": 1, "label": "🔑 Ключ energy", "w": 3},
    ],
    "legend": [
        {"type": "eco", "amount": 100000, "label": "💰 100 000 монет", "w": 10},
        {"type": "eco", "amount": 50000, "label": "🪙 50 000 монет", "w": 15},
        {"type": "p", "amount": 10000, "label": "⚡ 10 000 энергиков", "w": 10},
        {"type": "p", "amount": 5000, "label": "⚡ 5000 энергиков", "w": 15},
        {"type": "kit", "kit": "titan", "label": "🎒 Кит titan", "w": 10},
        {"type": "kit", "kit": "legenda", "label": "🎒 Кит legenda", "w": 8},
        {"type": "dc", "key": "cosmetics", "amount": 1, "label": "🔑 Ключ cosmetics", "w": 10},
        {"type": "dc", "key": "grief", "amount": 2, "label": "🔑 2 ключа grief", "w": 7},
        {"type": "unban", "label": "🛡 Разбан", "w": 3},
        {"type": "unmute", "label": "🔇 Размут", "w": 5},
    ],
}

# ─── CRAFT ───
CRAFT_ACTIONS = [
    {"id": "wood", "label": "🌲 Дерево", "rate": 1.0, "yield": 2},
    {"id": "stone", "label": "🪨 Камень", "rate": 0.85, "yield": 2},
    {"id": "iron", "label": "⚙️ Железо", "rate": 0.6, "yield": 1},
    {"id": "diamond", "label": "💎 Алмаз", "rate": 0.3, "yield": 1},
    {"id": "gold", "label": "🥇 Золото", "rate": 0.5, "yield": 1},
]
CRAFT_RECIPES = [
    ("wood_sword", "🪵 Деревянный меч", {"wood": 2}, 15),
    ("stone_sword", "🪨 Каменный меч", {"stone": 3}, 30),
    ("iron_sword", "⚔️ Железный меч", {"iron": 3, "wood": 2}, 80),
    ("iron_pick", "⛏ Железная кирка", {"iron": 3, "stone": 3}, 90),
    ("iron_armor", "🛡 Железная броня", {"iron": 8}, 200),
    ("diamond_sword", "💎 Алмазный меч", {"diamond": 3, "wood": 2}, 400),
    ("diamond_armor", "💎🛡 Алмазная броня", {"diamond": 8}, 800),
    ("totem", "🧿 Тотем", {"gold": 5, "diamond": 2}, 300),
]
CRAFT_TURNS = 10
CRAFT_COOLDOWN = 900  # 15 минут

# ─── DB ───
def db():
    c = sqlite3.connect(DB_PATH, timeout=15); c.row_factory = sqlite3.Row
    return c

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            tg_id INTEGER PRIMARY KEY, nick TEXT, coins INTEGER DEFAULT 100, xp INTEGER DEFAULT 0,
            streak INTEGER DEFAULT 0, last_daily TEXT, last_game TEXT, vault TEXT DEFAULT '[]',
            stats TEXT DEFAULT '{}', quests TEXT DEFAULT '{}', game TEXT DEFAULT '{}',
            ref_by INTEGER DEFAULT 0, ref_count INTEGER DEFAULT 0, sub_bonus INTEGER DEFAULT 0,
            bet INTEGER DEFAULT 25, promos TEXT DEFAULT '[]'
        )""")
        c.execute("CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS admins(tg_id INTEGER PRIMARY KEY)")
        c.execute("CREATE TABLE IF NOT EXISTS promos(code TEXT PRIMARY KEY, coins INT, xp INT, uses INT DEFAULT 0, max_uses INT DEFAULT 0)")
        c.execute("CREATE TABLE IF NOT EXISTS promo_used(code TEXT, tg_id INTEGER, PRIMARY KEY(code,tg_id))")
        c.execute("""CREATE TABLE IF NOT EXISTS shop_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT, name TEXT, emoji TEXT, price INTEGER,
            reward TEXT, limit_per_user INTEGER DEFAULT 0,
            description TEXT DEFAULT '', active INTEGER DEFAULT 1
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS purchases(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tg_id INTEGER, item_id INTEGER, nick TEXT,
            reward TEXT, created_at TEXT
        )""")
        cols = {r[1] for r in c.execute("PRAGMA table_info(users)").fetchall()}
        for n, d in [("promos", "TEXT DEFAULT '[]'"), ("nick", "TEXT"), ("coins", "INTEGER DEFAULT 100"),
                     ("xp", "INTEGER DEFAULT 0"), ("streak", "INTEGER DEFAULT 0"),
                     ("last_daily", "TEXT"), ("last_game", "TEXT"), ("vault", "TEXT DEFAULT '[]'"),
                     ("stats", "TEXT DEFAULT '{}'"), ("quests", "TEXT DEFAULT '{}'"),
                     ("game", "TEXT DEFAULT '{}'"), ("ref_by", "INTEGER DEFAULT 0"),
                     ("ref_count", "INTEGER DEFAULT 0"), ("sub_bonus", "INTEGER DEFAULT 0"),
                     ("bet", "INTEGER DEFAULT 25")]:
            if n not in cols:
                c.execute(f"ALTER TABLE users ADD COLUMN {n} {d}")
        if "mc_nick" in cols:
            try: c.execute("UPDATE users SET nick=mc_nick WHERE (nick IS NULL OR nick='') AND mc_nick IS NOT NULL")
            except Exception: pass
        c.commit()
        seed_shop()

def seed_shop():
    with db() as c:
        if c.execute("SELECT COUNT(*) FROM shop_items").fetchone()[0] > 0:
            return
        items = [
            ("coins", "1000 монет сервера", "💰", 50, {"type": "eco", "amount": 1000}, 0, "eco give 1000"),
            ("coins", "5000 монет сервера", "💰", 200, {"type": "eco", "amount": 5000}, 0, "eco give 5000"),
            ("coins", "10 000 монет сервера", "💎", 350, {"type": "eco", "amount": 10000}, 0, "eco give 10000"),
            ("coins", "100 000 монет сервера", "👑", 3000, {"type": "eco", "amount": 100000}, 0, "eco give 100000"),
            ("energy", "100 энергиков", "⚡", 30, {"type": "p", "amount": 100}, 0, "p give 100"),
            ("energy", "500 энергиков", "⚡", 120, {"type": "p", "amount": 500}, 0, "p give 500"),
            ("energy", "1000 энергиков", "⚡", 200, {"type": "p", "amount": 1000}, 0, "p give 1000"),
            ("energy", "10 000 энергиков", "🌩", 1500, {"type": "p", "amount": 10000}, 0, "p give 10000"),
            ("perks", "Разбан", "🛡", 500, {"type": "unban"}, 0, "unban"),
            ("perks", "Размут", "🔇", 200, {"type": "unmute"}, 0, "unmute"),
            ("kits", "Кит default", "🎒", 100, {"type": "kit", "kit": "default"}, 0, "kit default"),
            ("kits", "Кит iskra", "🎒", 200, {"type": "kit", "kit": "iskra"}, 0, "kit iskra"),
            ("kits", "Кит zoloto", "🎒", 300, {"type": "kit", "kit": "zoloto"}, 0, "kit zoloto"),
            ("kits", "Кит shlak", "🎒", 350, {"type": "kit", "kit": "shlak"}, 0, "kit shlak"),
            ("kits", "Кит platina", "🎒", 450, {"type": "kit", "kit": "platina"}, 0, "kit platina"),
            ("kits", "Кит titan", "🎒", 600, {"type": "kit", "kit": "titan"}, 0, "kit titan"),
            ("kits", "Кит legenda", "🎒", 800, {"type": "kit", "kit": "legenda"}, 0, "kit legenda"),
            ("keys", "Ключ free", "🔑", 100, {"type": "dc", "key": "free", "amount": 1}, 0, "dc givekey free 1"),
            ("keys", "Ключ coin", "🔑", 200, {"type": "dc", "key": "coin", "amount": 1}, 0, "dc givekey coin 1"),
            ("keys", "Ключ energy", "🔑", 250, {"type": "dc", "key": "energy", "amount": 1}, 0, "dc givekey energy 1"),
            ("keys", "Ключ cosmetics", "🔑", 300, {"type": "dc", "key": "cosmetics", "amount": 1}, 0, "dc givekey cosmetics 1"),
            ("keys", "Ключ grief", "🔑", 400, {"type": "dc", "key": "grief", "amount": 1}, 0, "dc givekey grief 1"),
            ("promos", "Промокод ENERGY20", "🎟", 300, {"type": "promo", "code": "ENERGY20", "percent": 20}, 1, "Скидка 20%"),
            ("promos", "Промокод ENERGY50", "🎟", 700, {"type": "promo", "code": "ENERGY50", "percent": 50}, 1, "Скидка 50%"),
        ]
        for cat, name, emoji, price, reward, lim, desc in items:
            c.execute("INSERT INTO shop_items(category,name,emoji,price,reward,limit_per_user,description) VALUES(?,?,?,?,?,?,?)",
                      (cat, name, emoji, price, json.dumps(reward, ensure_ascii=False), lim, desc))
        c.commit()

def get_u(tg_id: int):
    with db() as c:
        r = c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    if not r:
        with db() as c:
            c.execute("INSERT INTO users(tg_id) VALUES(?)", (tg_id,)); c.commit()
        return get_u(tg_id)
    u = dict(r)
    def _j(v, d):
        try: return json.loads(v) if v else d
        except Exception: return d
    u["vault"] = _j(u.get("vault"), [])
    u["stats"] = _j(u.get("stats"), {})
    u["quests"] = _j(u.get("quests"), {})
    u["game"] = _j(u.get("game"), {})
    u["promos"] = _j(u.get("promos"), [])
    return u

def save_u(tg_id: int, u: dict):
    with db() as c:
        c.execute("""UPDATE users SET nick=?,coins=?,xp=?,streak=?,last_daily=?,last_game=?,
            vault=?,stats=?,quests=?,game=?,ref_by=?,ref_count=?,sub_bonus=?,bet=?,promos=?
            WHERE tg_id=?""", (
            u.get("nick"), u.get("coins", 0), u.get("xp", 0), u.get("streak", 0),
            u.get("last_daily"), u.get("last_game"),
            json.dumps(u.get("vault", []), ensure_ascii=False),
            json.dumps(u.get("stats", {}), ensure_ascii=False),
            json.dumps(u.get("quests", {}), ensure_ascii=False),
            json.dumps(u.get("game", {}), ensure_ascii=False),
            u.get("ref_by", 0), u.get("ref_count", 0), u.get("sub_bonus", 0),
            u.get("bet", 25), json.dumps(u.get("promos", []), ensure_ascii=False), tg_id
        )); c.commit()

def cfg(k, default=None):
    with db() as c:
        r = c.execute("SELECT v FROM settings WHERE k=?", (k,)).fetchone()
    if r is None: return DEF_SETTINGS.get(k, default)
    try: return json.loads(r[0])
    except Exception: return r[0]

def set_cfg(k, v):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings(k,v) VALUES(?,?)", (k, json.dumps(v, ensure_ascii=False)))
        c.commit()

def get_pools():
    daily = cfg("pool_daily") or DEF_DAILY_POOL
    cases = cfg("pool_cases") or DEF_CASES
    if not isinstance(daily, list): daily = DEF_DAILY_POOL
    if not isinstance(cases, dict): cases = DEF_CASES
    for t in ("common", "epic", "legend"):
        if not isinstance(cases.get(t), list) or not cases[t]: cases[t] = DEF_CASES[t]
    return daily, cases

def is_admin(uid: int) -> bool:
    if uid in ADMIN_IDS: return True
    with db() as c:
        return c.execute("SELECT 1 FROM admins WHERE tg_id=?", (uid,)).fetchone() is not None

def get_quests(u: dict):
    today = date.today().isoformat()
    q = u.get("quests") or {}
    if q.get("date") != today:
        q = {"date": today, "prog": {"games": 0, "cases": 0, "daily": 0, "mines": 0, "sub": 0}, "claimed": []}
        u["quests"] = q
    return q

QUEST_DEFS = [
    ("games", "🎮 Сыграть 2 мини-игры", 2, 60, 200),
    ("cases", "📦 Открыть кейс", 1, 80, 250),
    ("daily", "🎁 Забрать ежедневку", 1, 50, 150),
    ("mines", "⛏ Победить в Шахте", 1, 100, 300),
    ("sub", "📢 Подписаться на @enworu", 1, 150, 300),
]

def rank(xp: int):
    rs = [(0, "🪵 Деревенский Шахтёр"), (500, "⛏ Опытный Рудокоп"), (1500, "⚔️ Рыцарь Эндера"),
          (4000, "🔥 Повелитель Незера"), (10000, "👑 Легенда EnergyWorld")]
    cur, nxt = rs[0], None
    for r in rs:
        if xp >= r[0]: cur = r
        elif nxt is None: nxt = r; break
    pct = 100 if not nxt else int((xp - cur[0]) / max(1, nxt[0] - cur[0]) * 100)
    return cur[1], (nxt[0] if nxt else None), max(0, min(100, pct))

def pick_w(items, wk="w"):
    tot = sum(max(1, int(i.get(wk, i.get("weight", 1)))) for i in items)
    r = random.uniform(0, tot); up = 0
    for i in items:
        w = max(1, int(i.get(wk, i.get("weight", 1))))
        if up + w >= r: return i
        up += w
    return items[-1]

# ─── BLACKJACK HELPERS ───
def bj_deck():
    d = []
    for s in "♠♥♦♣":
        for v in range(2, 11): d.append({"f": str(v), "v": v, "s": s})
        for f, v in [("J", 10), ("Q", 10), ("K", 10), ("A", 11)]: d.append({"f": f, "v": v, "s": s})
    random.shuffle(d); return d

def bj_val(h):
    t = sum(c["v"] for c in h); a = sum(1 for c in h if c["f"] == "A")
    while t > 21 and a > 0: t -= 10; a -= 1
    return t

def bj_fmt(h, hide=False):
    if hide: return " ".join(f"[{c['f']}{c['s']}]" for c in h[:-1]) + " [???]"
    return " ".join(f"[{c['f']}{c['s']}]" for c in h)

# ─── RCON ───
def _rpack(rid, tp, payload):
    d = struct.pack("<ii", rid, tp) + payload.encode() + b"\x00\x00"
    return struct.pack("<i", len(d)) + d

def _rrecv(s):
    rl = b""
    while len(rl) < 4:
        ch = s.recv(4 - len(rl))
        if not ch: return -1, 0, ""
        rl += ch
    ln = struct.unpack("<i", rl)[0]; d = b""
    while len(d) < ln:
        ch = s.recv(ln - len(d))
        if not ch: break
        d += ch
    if len(d) < 8: return -1, 0, ""
    rid, tp = struct.unpack("<ii", d[:8]); b = d[8:]
    while b.endswith(b"\x00"): b = b[:-1]
    return rid, tp, b.decode(errors="ignore")

def _rcon_sync(cmd):
    try:
        with socket.create_connection((RCON_HOST, RCON_PORT), timeout=5) as s:
            s.settimeout(3); s.sendall(_rpack(1, 3, RCON_PASSWORD))
            for _ in range(5):
                rid, tp, _ = _rrecv(s)
                if rid == -1: return ""
                if rid == 1 and tp == 2: break
            else: return ""
            s.sendall(_rpack(2, 2, cmd)); res = ""
            for _ in range(5):
                try: rid, tp, b = _rrecv(s)
                except socket.timeout: break
                if rid == -1: break
                if rid == 2:
                    res += b
                    if tp == 0: break
            return res
    except Exception as e:
        print("[RCON]", e); return ""

async def rcon(cmd: str): return await asyncio.to_thread(_rcon_sync, cmd)

async def broadcast_claim(nick: str):
    if not cfg("announce_rcon"): return
    msg = f"&6&l[⚡ ENERGY]&r &7Игрок &f{nick} &7забрал награду в Telegram! Забирай и ты → &b&nt.me/energyworld_app"
    res = await rcon(f"bc {msg}")
    if not res or "unknown" in str(res).lower() or "not found" in str(res).lower():
        await rcon(f"say {msg}")

async def execute_reward(uid: int, u: dict, rw: dict):
    t = rw.get("type")
    if t == "coins":
        u["coins"] += int(rw.get("amount", 0)); return True, f"+{rw.get('amount', 0)} 🪙"
    if t == "xp":
        u["xp"] += int(rw.get("points", 0)); return True, f"+{rw.get('points', 0)} XP"
    nick = u.get("nick")
    if not nick: return False, "Сначала привяжи ник"
    if t == "eco":
        a = int(rw.get("amount", 0)); await rcon(f"eco give {nick} {a}"); await broadcast_claim(nick); return True, f"+{a} монет сервера"
    if t == "p":
        a = int(rw.get("amount", 0)); await rcon(f"p give {nick} {a}"); await broadcast_claim(nick); return True, f"+{a} энергиков"
    if t == "unban":
        await rcon(f"unban {nick}"); await broadcast_claim(nick); return True, "Разбан выдан"
    if t == "unmute":
        await rcon(f"unmute {nick}"); await broadcast_claim(nick); return True, "Размут выдан"
    if t == "kit":
        await rcon(f"kit {rw.get('kit')} {nick}"); await broadcast_claim(nick); return True, f"Кит {rw.get('kit')} выдан"
    if t == "dc":
        await rcon(f"dc givekey {nick} {rw.get('key')} {int(rw.get('amount', 1))}"); await broadcast_claim(nick); return True, f"Ключ {rw.get('key')} x{rw.get('amount', 1)}"
    if t == "promo":
        u["promos"].append({"code": rw.get("code"), "percent": int(rw.get("percent", 0)), "used": False}); return True, f"Промокод {rw.get('code')} ({rw.get('percent')}%)"
    return False, "Неизвестный тип"

# ─── PILLOW ───
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u2640-\u2642\u2695-\u2696\u2705\u274C\u2B50\uFE0F]", flags=re.UNICODE)
def clean(s): return EMOJI_RE.sub("", str(s or "")).strip()

_fonts = {}
def font(sz, b=True):
    key = (sz, b)
    if key in _fonts: return _fonts[key]
    if not PIL_OK: return None
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if b else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf" if b else "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]
    local = DATA_DIR / ("f-bold.ttf" if b else "f-reg.ttf")
    if local.exists() and local.stat().st_size > 10000: cands.insert(0, str(local))
    for p in cands:
        if Path(p).exists():
            try: _fonts[key] = ImageFont.truetype(p, sz); return _fonts[key]
            except Exception: pass
    try: _fonts[key] = ImageFont.load_default(); return _fonts[key]
    except Exception: return None

def build_card(title, sub, lines, accent=(70, 130, 255), progress=None, footer="", mode=None, extra=None):
    if not PIL_OK: return None
    extra = extra or {}; W, H = 1000, 600
    img = Image.new("RGB", (W, H), (10, 13, 22)); d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(10 + 14 * t), int(13 + 18 * t), int(24 + 34 * t)))
    for x in range(0, W, 50): d.line([(x, 0), (x, H)], fill=(22, 28, 48))
    for y in range(0, H, 50): d.line([(0, y), (W, y)], fill=(22, 28, 48))
    d.rounded_rectangle((30, 26, W - 30, H - 26), radius=26, fill=(15, 19, 33), outline=(*accent,), width=3)
    d.rounded_rectangle((48, 38, 270, 68), radius=12, fill=accent)
    d.text((62, 43), "ENERGY WORLD", font=font(15), fill=(255, 255, 255))
    d.text((56, 86), clean(title)[:34], font=font(38), fill=(246, 249, 255))
    d.text((58, 136), clean(sub)[:76], font=font(19, False), fill=(160, 176, 212))
    d.line([(58, 170), (W - 58, 170)], fill=(48, 60, 96), width=2)
    y = 188
    for ln in lines[:6]:
        txt = clean(ln)
        if len(txt) > 78: txt = txt[:75] + "..."
        d.rounded_rectangle((58, y + 5, 68, y + 23), radius=4, fill=accent)
        d.text((82, y), txt, font=font(19), fill=(228, 235, 250))
        y += 30

    if mode == "mines":
        opened, mines = set(extra.get("opened", [])), set(extra.get("mines", []))
        bust, bet, mult = extra.get("bust"), extra.get("bet", 25), extra.get("mult", 1.0)
        sx, sy, cell, gap = 330, 190, 96, 12
        for i in range(9):
            r, c = divmod(i, 3); x = sx + c * (cell + gap); yy = sy + r * (cell + gap)
            if i in opened or bust:
                if i in mines: bg, bd, lb = (170, 35, 45), (255, 95, 105), "TNT"
                else: bg, bd, lb = (26, 78, 60), (75, 230, 145), "SAFE"
            else: bg, bd, lb = (30, 37, 60), (75, 95, 145), str(i + 1)
            d.rounded_rectangle((x, yy, x + cell, yy + cell), radius=14, fill=bg, outline=bd, width=2)
            f = font(22 if len(lb) < 3 else 15); bb = d.textbbox((0, 0), lb, font=f)
            d.text((x + (cell - (bb[2] - bb[0])) / 2, yy + (cell - (bb[3] - bb[1])) / 2 - 3), lb, font=f, fill=(255, 255, 255))
        d.text((58, 370), f"Ставка: {bet} | Множитель: x{mult:.2f} | Выигрыш: {int(bet * mult)}", font=font(19), fill=(190, 220, 200))
    elif mode == "boss":
        hp, mx = max(0, extra.get("hp", 0)), max(1, extra.get("max_hp", 1))
        pct = int(hp / mx * 100)
        d.text((58, 190), f"HP: {hp}/{mx}   Ходов: {extra.get('turns', 0)}   Урон: {extra.get('dmg', 0)}", font=font(20), fill=(255, 200, 210))
        d.rounded_rectangle((58, 232, W - 58, 276), radius=18, fill=(50, 24, 34))
        if pct > 0: d.rounded_rectangle((58, 232, 58 + int((W - 116) * pct / 100), 276), radius=18, fill=(230, 65, 85))
        d.text((58, 300), clean(extra.get("log", ""))[:70], font=font(20), fill=(255, 235, 180))
    elif mode == "wheel":
        cx, cy, R = 740, 370, 165
        segs = extra.get("segs", [0, 0.5, 1, 2, 3, 5]); res = extra.get("res_idx", 0)
        cols = [(80, 110, 220), (40, 50, 90), (230, 90, 110), (40, 50, 90), (245, 180, 60), (40, 50, 90), (90, 220, 140), (40, 50, 90)]
        import math
        for i, sg in enumerate(segs):
            a0 = -90 + i * 360 / len(segs); a1 = a0 + 360 / len(segs)
            d.pieslice((cx - R, cy - R, cx + R, cy + R), a0, a1, fill=cols[i % len(cols)], outline=(20, 24, 40))
            am = math.radians((a0 + a1) / 2)
            tx, ty = cx + math.cos(am) * (R * 0.62), cy + math.sin(am) * (R * 0.62)
            lb = f"x{sg:g}"; bb = d.textbbox((0, 0), lb, font=font(18))
            d.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lb, font=font(18), fill=(255, 255, 255))
        d.polygon([(cx, cy - R - 28), (cx - 18, cy - R + 12), (cx + 18, cy - R + 12)], fill=(255, 230, 90))
        d.ellipse((cx - 42, cy - 42, cx + 42, cy + 42), fill=(18, 22, 38), outline=(*accent,), width=3)
        d.text((cx - 24, cy - 14), f"x{segs[res]:g}", font=font(22), fill=(255, 235, 160))
    elif mode == "daily":
        streak, claimed = extra.get("streak", 0), extra.get("claimed", False)
        days = ["50", "75", "100", "150", "200", "300", "JACK"]
        x0, y0, bw, bh, gap = 58, 195, 112, 150, 14
        for i, val in enumerate(days):
            x = x0 + i * (bw + gap)
            done, cur = i < streak, i == streak and not claimed
            bg = (36, 46, 76) if cur else ((28, 72, 54) if done else (24, 29, 48))
            bd = (255, 200, 70) if cur else ((80, 220, 140) if done else (55, 68, 105))
            d.rounded_rectangle((x, y0, x + bw, y0 + bh), radius=12, fill=bg, outline=bd, width=2)
            d.text((x + 8, y0 + 10), f"D{i + 1}", font=font(16), fill=(230, 238, 255))
            d.text((x + 8, y0 + 52), val, font=font(17), fill=(255, 220, 120) if i == 6 else (190, 235, 210))
            if done: d.text((x + 22, y0 + 108), "OK", font=font(17), fill=(90, 240, 150))
            elif cur: d.text((x + 6, y0 + 108), "СЕЙЧАС", font=font(13), fill=(255, 210, 80))
    elif mode == "case":
        d.rounded_rectangle((360, 185, 640, 465), radius=22, fill=(28, 34, 58), outline=(*accent,), width=4)
        d.rectangle((360, 265, 640, 315), fill=accent)
        d.rectangle((478, 185, 522, 465), fill=accent)
        d.ellipse((485, 340, 515, 380), fill=(255, 235, 150))
        d.text((365, 490), clean(extra.get("label", ""))[:42], font=font(25), fill=(255, 240, 190))
    elif mode == "shop":
        d.rounded_rectangle((360, 185, 640, 465), radius=22, fill=(28, 34, 58), outline=(*accent,), width=4)
        d.rectangle((360, 270, 640, 330), fill=accent)
        d.rectangle((470, 185, 530, 465), fill=accent)
        d.text((365, 490), clean(extra.get("label", ""))[:42], font=font(25), fill=(255, 240, 190))
    elif mode == "craft":
        res = extra.get("res", {})
        y0 = 195
        items = [
            ("Дерево", res.get("wood", 0), (150, 100, 60)),
            ("Камень", res.get("stone", 0), (150, 150, 150)),
            ("Железо", res.get("iron", 0), (200, 210, 230)),
            ("Алмаз", res.get("diamond", 0), (80, 220, 240)),
            ("Золото", res.get("gold", 0), (245, 200, 60)),
        ]
        x0 = 58
        for i, (nm, cnt, col) in enumerate(items):
            x = x0 + i * 176
            d.rounded_rectangle((x, y0, x + 160, y0 + 130), radius=14, fill=(28, 34, 58), outline=col, width=3)
            d.text((x + 14, y0 + 14), nm, font=font(18), fill=(230, 240, 255))
            d.text((x + 14, y0 + 58), str(cnt), font=font(46), fill=col)
        if extra.get("turns") is not None:
            d.text((58, 350), f"Ходов: {extra['turns']}/{CRAFT_TURNS}", font=font(22), fill=(200, 220, 240))

    if progress:
        pct, label = max(0, min(100, int(progress[0]))), str(progress[1])
        by = H - 108
        d.text((58, by - 28), clean(label)[:70], font=font(17), fill=(190, 205, 240))
        d.rounded_rectangle((58, by, W - 58, by + 20), radius=10, fill=(26, 32, 54))
        if pct > 0: d.rounded_rectangle((58, by, 58 + max(20, int((W - 116) * pct / 100)), by + 20), radius=10, fill=accent)
    if footer:
        d.text((58, H - 68), clean(footer)[:92], font=font(15, False), fill=(120, 138, 180))
    buf = io.BytesIO(); img.save(buf, "PNG", optimize=True); return buf.getvalue()

async def send_card(target, title, sub, lines, kb=None, accent=(70, 130, 255), progress=None, footer="", mode=None, extra=None):
    png = await asyncio.to_thread(build_card, title, sub, lines, accent, progress, footer, mode, extra) if PIL_OK else None
    cap = f"<b>{html.escape(title)}</b>\n<i>{html.escape(sub)}</i>"
    if lines and mode is None:
        cap += "\n\n" + "\n".join(f"• {html.escape(x)}" for x in lines[:6])
    if png:
        try:
            if isinstance(target, CallbackQuery):
                msg = target.message
                if msg.photo:
                    try:
                        await msg.edit_media(
                            InputMediaPhoto(media=BufferedInputFile(png, "card.png"), caption=cap, parse_mode="HTML"),
                            reply_markup=kb
                        )
                    except TelegramBadRequest as e:
                        if "message is not modified" not in str(e).lower():
                            await msg.answer_photo(BufferedInputFile(png, "card.png"), caption=cap, reply_markup=kb, parse_mode="HTML")
                    return
                try: await msg.delete()
                except Exception: pass
                await target.message.answer_photo(BufferedInputFile(png, "card.png"), caption=cap, reply_markup=kb, parse_mode="HTML")
                return
            await target.answer_photo(BufferedInputFile(png, "card.png"), caption=cap, reply_markup=kb, parse_mode="HTML")
            return
        except Exception as e:
            print("[CARD photo]", e)
    txt = f"<b>{html.escape(title)}</b>\n{html.escape(sub)}\n\n" + "\n".join(f"• {html.escape(x)}" for x in lines)
    if isinstance(target, CallbackQuery):
        try:
            await target.message.edit_text(txt, reply_markup=kb, parse_mode="HTML")
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e).lower():
                await target.message.answer(txt, reply_markup=kb, parse_mode="HTML")
        except Exception:
            await target.message.answer(txt, reply_markup=kb, parse_mode="HTML")
    else:
        await target.answer(txt, reply_markup=kb, parse_mode="HTML")

# ─── KEYBOARDS ───
def bottom_kb(uid):
    rows = [
        [KeyboardButton(text="🎮 Игры"), KeyboardButton(text="🛒 Магазин")],
        [KeyboardButton(text="🎁 Ежедневно"), KeyboardButton(text="📦 Кейсы")],
        [KeyboardButton(text="🏆 Сокровищница"), KeyboardButton(text="👤 Профиль")],
        [KeyboardButton(text="📢 Канал @enworu"), KeyboardButton(text="🔗 Привязать ник")],
    ]
    rows.append([KeyboardButton(text="ℹ️ Помощь")] + ([KeyboardButton(text="👑 Админка")] if is_admin(uid) else []))
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

def kb_back(to="main_menu"):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Назад", callback_data=to)]])

def kb_main():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Мини-игры", callback_data="games"), InlineKeyboardButton(text="🛒 Магазин", callback_data="shop")],
        [InlineKeyboardButton(text="📦 Кейсы", callback_data="cases"), InlineKeyboardButton(text="🎁 Ежедневный бонус", callback_data="daily")],
        [InlineKeyboardButton(text="🗡 Квесты", callback_data="quests"), InlineKeyboardButton(text="📢 Подписка @enworu", callback_data="sub_check")],
        [InlineKeyboardButton(text="🏆 Эндер-Сокровищница", callback_data="vault")],
        [InlineKeyboardButton(text="👤 Профиль", callback_data="profile"), InlineKeyboardButton(text="🔗 Ник", callback_data="link")],
        [InlineKeyboardButton(text="🌐 Сайт", url="https://www.enwo.ru"), InlineKeyboardButton(text="📢 Канал", url=CHANNEL_URL)],
    ])

def kb_games():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⛏ Шахта Дракона", callback_data="mines_menu"),
         InlineKeyboardButton(text="🐉 Битва с Боссом", callback_data="boss_start")],
        [InlineKeyboardButton(text="🎰 Колесо Фортуны", callback_data="roul_menu"),
         InlineKeyboardButton(text="🧠 Викторина", callback_data="quiz_start")],
        [InlineKeyboardButton(text="🔨 Крафт-мастерская", callback_data="craft_menu"),
         InlineKeyboardButton(text="🃏 Блэкджек", callback_data="bj_menu")],
        [InlineKeyboardButton(text="🎡 Рулетка", callback_data="roulette_menu")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
    ])

def kb_cases():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"⛏ Шахтёрский — {cfg('case_common')} 🪙", callback_data="case_common")],
        [InlineKeyboardButton(text=f"🔮 Эпический — {cfg('case_epic')} 🪙", callback_data="case_epic")],
        [InlineKeyboardButton(text=f"🔥 Легендарный — {cfg('case_legend')} 🪙", callback_data="case_legend")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
    ])

def kb_shop_cats():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💰 Монеты сервера", callback_data="shopcat_coins"), InlineKeyboardButton(text="⚡ Энергики", callback_data="shopcat_energy")],
        [InlineKeyboardButton(text="🛡 Привилегии", callback_data="shopcat_perks"), InlineKeyboardButton(text="🎒 Киты", callback_data="shopcat_kits")],
        [InlineKeyboardButton(text="🔑 Ключи DonateCase", callback_data="shopcat_keys"), InlineKeyboardButton(text="🎟 Промокоды", callback_data="shopcat_promos")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
    ])

def kb_mines_bet(bet):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➖ -10", callback_data="mb_m"), InlineKeyboardButton(text=f"Ставка: {bet} 🪙", callback_data="noop"), InlineKeyboardButton(text="➕ +10", callback_data="mb_p")],
        [InlineKeyboardButton(text="▶️ НАЧАТЬ СПУСК", callback_data="mines_start")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])

def kb_mines_grid(g):
    rows, op = [], set(g.get("opened", []))
    for r in range(3):
        rows.append([InlineKeyboardButton(text=("💎" if r * 3 + c in op else f"⬜ {r * 3 + c + 1}"), callback_data=f"mines_pick_{r * 3 + c}") for c in range(3)])
    rows.append([InlineKeyboardButton(text=f"💰 ЗАБРАТЬ {int(g.get('bet', 25) * g.get('mult', 1))} 🪙", callback_data="mines_cash")])
    rows.append([InlineKeyboardButton(text="🔙 К играм", callback_data="games")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def kb_boss():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚔️ Удар", callback_data="boss_normal"), InlineKeyboardButton(text="💥 Крит", callback_data="boss_crit")],
        [InlineKeyboardButton(text="⚡ Ярость (40 🪙)", callback_data="boss_fury")],
        [InlineKeyboardButton(text="🏳 Завершить рейд", callback_data="boss_finish")],
    ])

def kb_roul(bet):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➖ -10", callback_data="rb_m"), InlineKeyboardButton(text=f"Ставка: {bet} 🪙", callback_data="noop"), InlineKeyboardButton(text="➕ +10", callback_data="rb_p")],
        [InlineKeyboardButton(text="🎰 КРУТИТЬ!", callback_data="roul_spin")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])

def kb_admin():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="adm_stats"), InlineKeyboardButton(text="🛒 Магазин", callback_data="adm_shop")],
        [InlineKeyboardButton(text="⚙️ Экономика", callback_data="adm_econ"), InlineKeyboardButton(text="🎁 Пулы кейсов", callback_data="adm_pools")],
        [InlineKeyboardButton(text="💰 +100 🪙 себе", callback_data="adm_self_100"), InlineKeyboardButton(text="💰 +500 🪙 себе", callback_data="adm_self_500"), InlineKeyboardButton(text="💰 +1000 🪙", callback_data="adm_self_1000")],
        [InlineKeyboardButton(text="⭐ +500 XP", callback_data="adm_self_xp"), InlineKeyboardButton(text="💎 +Алмаз в сокровищницу", callback_data="adm_self_item")],
        [InlineKeyboardButton(text="👤 Выдать пользователю", callback_data="adm_input_give")],
        [InlineKeyboardButton(text="📦 Промокод создать", callback_data="adm_input_promo"), InlineKeyboardButton(text="📢 Рассылка", callback_data="adm_input_bcast")],
        [InlineKeyboardButton(text="🔧 RCON команда", callback_data="adm_input_rcon")],
        [InlineKeyboardButton(text="👑 Админы", callback_data="adm_admins"), InlineKeyboardButton(text=f"🛠 Тех.работы: {'ON' if cfg('maintenance') else 'OFF'}", callback_data="adm_maint")],
        [InlineKeyboardButton(text="🔄 Сбросить кулдауны всем", callback_data="adm_reset_cd")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
    ])

def kb_adm_shop_item(item_id, active):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Изменить цену", callback_data=f"adm_shop_price_{item_id}")],
        [InlineKeyboardButton(text=f"🔄 {'Выключить' if active else 'Включить'}", callback_data=f"adm_shop_toggle_{item_id}")],
        [InlineKeyboardButton(text="🗑 Удалить", callback_data=f"adm_shop_del_{item_id}")],
        [InlineKeyboardButton(text="🔙 К категориям", callback_data="adm_shop")],
    ])

class NickFSM(StatesGroup): wait = State()
class AdmFSM(StatesGroup): wait = State()

@dp.message.middleware()
async def mw_m(handler, message: Message, data):
    if cfg("maintenance") and not is_admin(message.from_user.id):
        await message.answer("🛠 Бот на тех. работах. Заходи позже!"); return
    return await handler(message, data)

@dp.callback_query.middleware()
async def mw_c(handler, call: CallbackQuery, data):
    if cfg("maintenance") and not is_admin(call.from_user.id):
        await call.answer("🛠 Тех. работы", show_alert=True); return
    return await handler(call, data)

# ─── MENU ───
async def show_main(t):
    uid = t.from_user.id; u = get_u(uid); rk, nx, pct = rank(u["xp"])
    lines = [
        f"🪙 Баланс бота: {u['coins']} 🪙",
        f"⭐ XP: {u['xp']} ({rk})",
        f"🏆 В Сокровищнице: {len(u['vault'])} наград",
        f"📢 Канал: t.me/{CHANNEL} | {SERVER}",
    ]
    await send_card(t, "ENERGY WORLD", f"Привет, {u['nick'] or 'Игрок'}! Магазин, кейсы и игры ждут.",
                    lines, kb_main(), (75, 135, 255), (pct, f"Ранг: {rk}" + (f" → {nx} XP" if nx else " MAX")),
                    f"{SERVER} • {SITE} • t.me/{CHANNEL}")

async def show_profile(t):
    u = get_u(t.from_user.id); rk, nx, pct = rank(u["xp"]); st = u["stats"]
    promos = u.get("promos") or []
    promo_txt = ", ".join(f"{p['code']}({p['percent']}%)" for p in promos) if promos else "нет"
    lines = [
        f"🎮 Ник: {u['nick'] or 'не привязан'}",
        f"🪙 Монеты бота: {u['coins']} | ⭐ XP: {u['xp']}",
        f"🔥 Стрик: {u['streak']} дн. | 🏆 В хранилище: {len(u['vault'])}",
        f"🎯 Побед: {st.get('wins', 0)} | 📦 Кейсов: {st.get('cases', 0)} | 🐉 Боссов: {st.get('boss_kills', 0)}",
        f"🎟 Промокоды: {promo_txt}",
        f"🔗 Ссылка: t.me/{BOT_USERNAME}?start=ref_{u['tg_id']}",
    ]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 Магазин", callback_data="shop"), InlineKeyboardButton(text="🎁 Ежедневно", callback_data="daily")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
    ])
    await send_card(t, "ПРОФИЛЬ ИГРОКА", f"Ранг: {rk}", lines, kb, (80, 200, 150),
                    (pct, rk + (f" → {nx} XP" if nx else " MAX")), f"t.me/{CHANNEL} • {SITE}")

async def show_cases(t):
    lines = [
        f"⛏ Шахтёрский — {cfg('case_common')} 🪙",
        f"🔮 Эпический — {cfg('case_epic')} 🪙",
        f"🔥 Легендарный — {cfg('case_legend')} 🪙",
        "Внутри: серверные монеты, энергики, киты, ключи, промокоды, разбан/размут!",
    ]
    await send_card(t, "📦 КЕЙСЫ ENERGYWORLD", "Крути кейсы и получай награды в Minecraft",
                    lines, kb_cases(), (255, 140, 60), mode="case", extra={"label": "Выбери кейс ниже"})

async def show_shop(t):
    u = get_u(t.from_user.id)
    lines = [
        f"🪙 Твой баланс: {u['coins']} бот-монет",
        "💰 Монеты сервера — eco give",
        "⚡ Энергики — p give",
        "🛡 Разбан / Размут — unban / unmute",
        "🎒 Киты: default, iskra, zoloto, shlak, platina, titan, legenda",
        "🔑 Ключи DonateCase: free, coin, energy, cosmetics, grief",
        "🎟 Промокоды: ENERGY20, ENERGY50",
    ]
    await send_card(t, "🛒 МАГАЗИН ENERGYWORLD", "Покупай награды за бот-монеты и получай их в игре!",
                    lines, kb_shop_cats(), (255, 170, 60), mode="shop", extra={"label": "Выбери категорию"})

async def show_shop_cat(t, cat):
    u = get_u(t.from_user.id)
    titles = {"coins": ("💰 МОНЕТЫ СЕРВЕРА", "eco give"), "energy": ("⚡ ЭНЕРГИКИ", "p give"),
              "perks": ("🛡 ПРИВИЛЕГИИ", "unban / unmute"), "kits": ("🎒 КИТЫ", "kit <name>"),
              "keys": ("🔑 КЛЮЧИ DONATECASE", "dc givekey"), "promos": ("🎟 ПРОМОКОДЫ", "скидки")}
    title, sub = titles.get(cat, ("МАГАЗИН", ""))
    with db() as c:
        items = c.execute("SELECT * FROM shop_items WHERE category=? AND active=1 ORDER BY price", (cat,)).fetchall()
    if not items:
        await send_card(t, title, "Нет товаров", ["Скоро появятся!"], kb_back("shop"), (255, 170, 60)); return
    kb = []
    for it in items:
        kb.append([InlineKeyboardButton(text=f"{it['emoji']} {it['name']} — {it['price']} 🪙", callback_data=f"shop_buy_{it['id']}")])
    kb.append([InlineKeyboardButton(text="🔙 К категориям", callback_data="shop")])
    await send_card(t, title, f"Баланс: {u['coins']} 🪙 • {sub}",
                    [], InlineKeyboardMarkup(inline_keyboard=kb), (255, 170, 60), mode="shop", extra={"label": cat.upper()})

async def show_daily(t):
    uid = t.from_user.id; u = get_u(uid); now = datetime.now()
    last = datetime.fromisoformat(u["last_daily"]) if u.get("last_daily") else None
    claimed = bool(last and now - last < timedelta(hours=24))
    if claimed:
        left = timedelta(hours=24) - (now - last); h, rem = divmod(int(left.total_seconds()), 3600)
        await send_card(t, "ЕЖЕДНЕВНЫЙ СУНДУК", f"Серия {u['streak']}/7 • уже получено",
                        [f"⏳ Следующий через {h}ч {rem // 60}м"], kb_back(), (240, 180, 60),
                        mode="daily", extra={"streak": u["streak"], "claimed": True}); return
    if last and now - last > timedelta(hours=48): u["streak"] = 0
    streak = min(7, u.get("streak", 0) + 1)
    base = int(cfg("daily_base")); coins = int(base * (1 + 0.25 * (streak - 1)))
    u["coins"] += coins; u["xp"] += 100; u["streak"] = streak; u["last_daily"] = now.isoformat()
    q = get_quests(u); q["prog"]["daily"] = q["prog"].get("daily", 0) + 1
    lines = [f"🪙 +{coins} бот-монет", "⭐ +100 XP"]
    save_u(uid, u)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 В магазин", callback_data="shop"), InlineKeyboardButton(text="🎮 В игры", callback_data="games")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
    ])
    await send_card(t, "🎁 СУНДУК ОТКРЫТ!", f"День {streak} из 7 • Награда получена",
                    lines, kb, (245, 185, 55), mode="daily", extra={"streak": streak, "claimed": False})

async def show_quests(t):
    uid = t.from_user.id; u = get_u(uid); q = get_quests(u); save_u(uid, u)
    lines, kb_rows = [], []
    for k, title, tgt, rc, rx in QUEST_DEFS:
        pr = q["prog"].get(k, 0); done = k in q["claimed"]
        lines.append(f"{title} — {'✅ Получено' if done else f'{min(pr, tgt)}/{tgt}'} (+{rc}🪙, +{rx}XP)")
        if pr >= tgt and not done:
            kb_rows.append([InlineKeyboardButton(text=f"✅ Забрать: {title}", callback_data=f"qclaim_{k}")])
    kb_rows.append([InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")])
    await send_card(t, "🗡 ЕЖЕДНЕВНЫЕ КВЕСТЫ", "Выполняй задания, подпишись на @enworu и забирай награды!",
                    lines, InlineKeyboardMarkup(inline_keyboard=kb_rows), (255, 105, 160), footer="Сброс каждый день • @enworu")

async def show_vault(t):
    uid = t.from_user.id; u = get_u(uid); items = u["vault"]
    if not items:
        lines = ["Пока пусто!", "Открывай кейсы, играй в игры, забирай ежедневку и подписку на @enworu."]
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎮 В игры", callback_data="games"), InlineKeyboardButton(text="📦 Кейсы", callback_data="cases")],
            [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
        ])
        await send_card(t, "🏆 ЭНДЕР-СОКРОВИЩНИЦА", "Тут появятся твои награды для Minecraft", lines, kb, (160, 90, 255)); return
    lines = [f"{i + 1}. {x.get('label', x.get('item', 'Награда'))}" for i, x in enumerate(items[:10])]
    if len(items) > 10: lines.append(f"...и ещё {len(items) - 10}")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📥 Забрать всё в Minecraft ({len(items)})", callback_data="vault_claim")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
    ])
    await send_card(t, "🏆 ЭНДЕР-СОКРОВИЩНИЦА", f"Готово к выдаче: {len(items)} • Ник: {u['nick'] or 'не привязан'}",
                    lines, kb, (160, 90, 255), footer=f"{SERVER} • t.me/{CHANNEL}")

# ─── START ───
@dp.message(Command("start"))
async def cmd_start(m: Message):
    uid = m.from_user.id; u = get_u(uid)
    arg = (m.text or "").split(maxsplit=1)
    if len(arg) > 1 and arg[1].startswith("ref_"):
        try: ref = int(arg[1][4:])
        except Exception: ref = 0
        if ref and ref != uid and not u.get("ref_by"):
            u["ref_by"] = ref; u["coins"] += 75; save_u(uid, u)
            ru = get_u(ref); ru["coins"] += 75; ru["ref_count"] = ru.get("ref_count", 0) + 1; save_u(ref, ru)
    await show_main(m)

@dp.callback_query(F.data == "main_menu")
async def cb_main(c: CallbackQuery): await c.answer(); await show_main(c)

@dp.callback_query(F.data == "profile")
async def cb_profile(c: CallbackQuery): await c.answer(); await show_profile(c)

@dp.callback_query(F.data == "games")
async def cb_games(c: CallbackQuery):
    await c.answer()
    lines = ["⛏ Шахта Дракона — множитель до x5", "🐉 Битва с Боссом — рейд с дропом",
             "🎰 Колесо Фортуны — до x5", "🧠 Викторина Minecraft — 3 вопроса",
             "🔨 Крафт-мастерская — собирай ресурсы и крафть", "🃏 Блэкджек — до 21, x2.5 за блэкджек",
             "🎡 Рулетка — красное/чёрное x2, зеро x14"]
    await send_card(c, "🎮 ИГРОВОЙ ЦЕНТР", "Выбирай режим — все награды без дюпов", lines, kb_games(), (110, 100, 255))

@dp.callback_query(F.data == "cases")
async def cb_cases(c: CallbackQuery): await c.answer(); await show_cases(c)

@dp.callback_query(F.data == "shop")
async def cb_shop(c: CallbackQuery): await c.answer(); await show_shop(c)

@dp.callback_query(F.data.startswith("shopcat_"))
async def cb_shop_cat(c: CallbackQuery):
    cat = c.data.split("_", 1)[1]; await c.answer(); await show_shop_cat(c, cat)

@dp.callback_query(F.data.startswith("shop_buy_"))
async def cb_shop_buy(c: CallbackQuery):
    item_id = int(c.data.rsplit("_", 1)[1]); uid = c.from_user.id; u = get_u(uid)
    with db() as conn:
        item = conn.execute("SELECT * FROM shop_items WHERE id=? AND active=1", (item_id,)).fetchone()
    if not item:
        await c.answer("Товар недоступен", show_alert=True); return
    if u["coins"] < item["price"]:
        await c.answer(f"Не хватает {item['price'] - u['coins']} 🪙", show_alert=True); return
    rw = json.loads(item["reward"])
    if rw.get("type") not in ("coins", "xp") and not u.get("nick"):
        await c.answer("Сначала привяжи Minecraft-ник!", show_alert=True); return
    if item["limit_per_user"] > 0:
        with db() as conn:
            cnt = conn.execute("SELECT COUNT(*) FROM purchases WHERE tg_id=? AND item_id=?", (uid, item_id)).fetchone()[0]
        if cnt >= item["limit_per_user"]:
            await c.answer("Лимит покупок исчерпан", show_alert=True); return
    u["coins"] -= item["price"]
    ok, msg = await execute_reward(uid, u, rw)
    if not ok:
        u["coins"] += item["price"]; await c.answer(msg, show_alert=True); return
    save_u(uid, u)
    with db() as conn:
        conn.execute("INSERT INTO purchases(tg_id,item_id,nick,reward,created_at) VALUES(?,?,?,?,?)",
                     (uid, item_id, u.get("nick"), json.dumps(rw, ensure_ascii=False), datetime.now().isoformat()))
        conn.commit()
    st = u["stats"]; st["buy_count"] = st.get("buy_count", 0) + 1; u["stats"] = st; save_u(uid, u)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 Ещё товар", callback_data="shop")],
        [InlineKeyboardButton(text="👤 Профиль", callback_data="profile"), InlineKeyboardButton(text="🔙 Меню", callback_data="main_menu")],
    ])
    await c.answer(f"Куплено: {item['name']}")
    await send_card(c, "✅ ПОКУПКА УСПЕШНА!", f"{item['emoji']} {item['name']} за {item['price']} 🪙",
                    [f"🎁 {msg}", f"👤 Ник: {u.get('nick') or '—'}", f"💰 Осталось: {u['coins']} бот-монет"],
                    kb, (90, 200, 130), footer=f"{SERVER} • t.me/{CHANNEL}")

@dp.callback_query(F.data == "daily")
async def cb_daily(c: CallbackQuery): await c.answer(); await show_daily(c)

@dp.callback_query(F.data == "quests")
async def cb_quests(c: CallbackQuery): await c.answer(); await show_quests(c)

@dp.callback_query(F.data == "vault")
async def cb_vault(c: CallbackQuery): await c.answer(); await show_vault(c)

@dp.callback_query(F.data == "link")
async def cb_link(c: CallbackQuery, state: FSMContext):
    await c.message.answer("🔗 Введи Minecraft-ник (латиница/цифры/_, до 16 символов):", reply_markup=kb_back())
    await state.set_state(NickFSM.wait); await c.answer()

@dp.message(NickFSM.wait)
async def msg_nick(m: Message, state: FSMContext):
    if m.text in ("🎮 Игры", "🛒 Магазин", "🎁 Ежедневно", "📦 Кейсы", "🗡 Квесты",
                  "🏆 Сокровищница", "👤 Профиль", "📢 Канал @enworu", "ℹ️ Помощь",
                  "👑 Админка", "🔗 Привязать ник"):
        await state.clear(); return await fallback(m)
    nick = (m.text or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", nick):
        await m.answer("❌ Только латиница/цифры/_, 3–16 символов. Попробуй ещё:"); return
    u = get_u(m.from_user.id); u["nick"] = nick; save_u(m.from_user.id, u)
    await state.clear()
    await m.answer(f"✅ Ник <b>{html.escape(nick)}</b> привязан!", reply_markup=bottom_kb(m.from_user.id), parse_mode="HTML")

# ─── CASES ───
@dp.callback_query(F.data.startswith("case_"))
async def cb_case_open(c: CallbackQuery):
    tier = c.data.split("_", 1)[1]
    if tier not in ("common", "epic", "legend"): await c.answer(); return
    uid = c.from_user.id; u = get_u(uid); price = int(cfg(f"case_{tier}"))
    if u["coins"] < price:
        await c.answer(f"Не хватает {price - u['coins']} 🪙", show_alert=True); return
    if not u.get("nick"):
        await c.answer("Сначала привяжи Minecraft-ник!", show_alert=True); return
    _, cases = get_pools(); rw = dict(pick_w(cases[tier]))
    u["coins"] -= price
    ok, msg = await execute_reward(uid, u, rw)
    if not ok:
        u["coins"] += price; await c.answer(msg, show_alert=True); return
    st = u["stats"]; st["cases"] = st.get("cases", 0) + 1; u["stats"] = st
    q = get_quests(u); q["prog"]["cases"] = q["prog"].get("cases", 0) + 1
    save_u(uid, u)
    acc = {"common": (90, 160, 255), "epic": (180, 90, 255), "legend": (255, 140, 40)}[tier]
    names = {"common": "⛏ ШАХТЁРСКИЙ КЕЙС", "epic": "🔮 ЭПИЧЕСКИЙ КЕЙС", "legend": "🔥 ЛЕГЕНДАРНЫЙ КЕЙС"}
    lines = [f"Выпало: {rw.get('label', msg)}", f"Списано: {price} 🪙", f"Результат: {msg}"]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📦 Открыть ещё", callback_data="cases"), InlineKeyboardButton(text="🛒 Магазин", callback_data="shop")],
        [InlineKeyboardButton(text="🔙 Меню", callback_data="main_menu")],
    ])
    await c.answer("Кейс открыт!")
    await send_card(c, names[tier], f"Поздравляем, {u['nick']}!", lines, kb, acc, mode="case", extra={"label": rw.get("label", "")})

# ─── VAULT CLAIM ───
@dp.callback_query(F.data == "vault_claim")
async def cb_vault_claim(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid)
    if not u.get("nick"):
        await c.answer("Сначала привяжи ник!", show_alert=True); return
    if not u["vault"]:
        await c.answer("Сокровищница пуста", show_alert=True); return
    lines = ["📦 Выдано в Minecraft:"]
    for rw in u["vault"]:
        ok, msg = await execute_reward(uid, u, rw)
        lines.append(f"{'✅' if ok else '❌'} {rw.get('label', '')} — {msg}")
    u["vault"] = []; save_u(uid, u)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 В магазин", callback_data="shop"), InlineKeyboardButton(text="🎮 В игры", callback_data="games")],
        [InlineKeyboardButton(text="🔙 Меню", callback_data="main_menu")],
    ])
    await c.answer("Выдано в Minecraft!")
    await send_card(c, "📥 НАГРАДЫ ВЫДАНЫ!", f"Игрок {u['nick']} • {SERVER}", lines, kb, (70, 220, 130), footer=f"t.me/{CHANNEL}")

# ─── MINES ───
MULTS = [1.0, 1.25, 1.6, 2.1, 2.8, 3.8, 5.0]

@dp.callback_query(F.data == "mines_menu")
async def cb_mines_menu(c: CallbackQuery):
    u = get_u(c.from_user.id); bet = max(10, min(u.get("bet", 25), u["coins"] or 10))
    await c.answer()
    lines = [f"Ставка: {bet} 🪙", "На поле 3x3 спрятаны TNT. Открывай SAFE-блоки и множь ставку!",
             "Множители: " + " → ".join(f"x{x}" for x in MULTS[1:])]
    await send_card(c, "⛏ ШАХТА ДРАКОНА", "Настрой ставку и начни спуск", lines, kb_mines_bet(bet), (75, 220, 140))

@dp.callback_query(F.data.in_({"mb_m", "mb_p"}))
async def cb_mines_bet(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid)
    u["bet"] = max(10, min(u.get("bet", 25) + (-10 if c.data == "mb_m" else 10), max(10, u["coins"])))
    save_u(uid, u); await c.answer(f"Ставка: {u['bet']} 🪙")
    lines = [f"Ставка: {u['bet']} 🪙", "Нажми «НАЧАТЬ СПУСК»!"]
    await send_card(c, "⛏ ШАХТА ДРАКОНА", "Настрой ставку", lines, kb_mines_bet(u["bet"]), (75, 220, 140))

@dp.callback_query(F.data == "mines_start")
async def cb_mines_start(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); bet = max(10, min(u.get("bet", 25), u["coins"]))
    if u["coins"] < 10:
        await c.answer("Минимум 10 🪙", show_alert=True); return
    u["coins"] -= bet; tnt = max(1, min(5, int(cfg("mines_tnt"))))
    mines = random.sample(range(9), tnt)
    g = {"type": "mines", "bet": bet, "mines": mines, "opened": [], "mult": 1.0}
    u["game"] = g; st = u["stats"]; st["games"] = st.get("games", 0) + 1; u["stats"] = st
    q = get_quests(u); q["prog"]["games"] = q["prog"].get("games", 0) + 1
    save_u(uid, u)
    await c.answer("Спуск начат!")
    await send_card(c, "⛏ ШАХТА ДРАКОНА", f"Ставка: {bet} 🪙 • Открыто: 0/{9 - tnt}",
                    ["Множитель: x1.00", "Осторожно, TNT!"], kb_mines_grid(g), (75, 220, 140),
                    mode="mines", extra={"opened": [], "mines": mines, "bust": False, "bet": bet, "mult": 1.0})

@dp.callback_query(F.data.startswith("mines_pick_"))
async def cb_mines_pick(c: CallbackQuery):
    idx = int(c.data.rsplit("_", 1)[1]); uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "mines":
        await c.answer("Игра не активна", show_alert=True); return
    if idx in g["opened"]:
        await c.answer("Уже открыто"); return
    if idx in g["mines"]:
        u["game"] = {}; st = u["stats"]; st["mines_loss"] = st.get("mines_loss", 0) + 1; u["stats"] = st; save_u(uid, u)
        await c.answer("💥 БУМ!", show_alert=True)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔁 Ещё раз", callback_data="mines_menu")],
            [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
        ])
        await send_card(c, "💥 ВЗРЫВ!", f"Потеряно {g['bet']} 🪙",
                        [f"TNT на блоке {idx + 1}", "Попробуй ещё раз!"], kb, (240, 70, 80),
                        mode="mines", extra={"opened": g["opened"], "mines": g["mines"], "bust": True, "bet": g["bet"], "mult": g["mult"]})
        return
    g["opened"].append(idx); g["mult"] = MULTS[min(len(g["opened"]), len(MULTS) - 1)]
    safe_count = 9 - len(g["mines"])
    if len(g["opened"]) >= safe_count:
        win = int(g["bet"] * g["mult"]); u["coins"] += win; u["xp"] += 150
        st = u["stats"]; st["wins"] = st.get("wins", 0) + 1; st["mines_win"] = st.get("mines_win", 0) + 1; u["stats"] = st
        q = get_quests(u); q["prog"]["mines"] = q["prog"].get("mines", 0) + 1
        u["game"] = {}; save_u(uid, u)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔁 Играть снова", callback_data="mines_menu")],
            [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
        ])
        await c.answer("🏆 ИДЕАЛЬНАЯ ШАХТА!")
        await send_card(c, "🏆 ИДЕАЛЬНАЯ ШАХТА!", "Все SAFE-блоки открыты!",
                        [f"💰 +{win} 🪙 (x{g['mult']:.2f})", "⭐ +150 XP"], kb, (75, 230, 150),
                        mode="mines", extra={"opened": g["opened"], "mines": g["mines"], "bust": False, "bet": g["bet"], "mult": g["mult"]})
        return
    u["game"] = g; save_u(uid, u)
    await c.answer(f"Безопасно! x{g['mult']:.2f}")
    pot = int(g["bet"] * g["mult"])
    await send_card(c, "⛏ ШАХТА ДРАКОНА", f"Открыто: {len(g['opened'])}/{safe_count} • x{g['mult']:.2f}",
                    [f"Можно забрать: {pot} 🪙", "Продолжай или забирай!"], kb_mines_grid(g), (75, 220, 140),
                    mode="mines", extra={"opened": g["opened"], "mines": g["mines"], "bust": False, "bet": g["bet"], "mult": g["mult"]})

@dp.callback_query(F.data == "mines_cash")
async def cb_mines_cash(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "mines":
        await c.answer("Нет активной игры", show_alert=True); return
    win = int(g["bet"] * g["mult"]); u["coins"] += win; u["xp"] += 100
    st = u["stats"]; st["wins"] = st.get("wins", 0) + 1; st["mines_win"] = st.get("mines_win", 0) + 1; u["stats"] = st
    q = get_quests(u); q["prog"]["mines"] = q["prog"].get("mines", 0) + 1
    u["game"] = {}; save_u(uid, u)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔁 Ещё раунд", callback_data="mines_menu")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])
    await c.answer(f"Забрано +{win} 🪙")
    await send_card(c, "💰 ВЫИГРЫШ ЗАБРАН!", "Шахта пройдена",
                    [f"🪙 +{win} (x{g['mult']:.2f})", "⭐ +100 XP"], kb, (255, 200, 70),
                    mode="mines", extra={"opened": g["opened"], "mines": g["mines"], "bust": False, "bet": g["bet"], "mult": g["mult"]})

# ─── BOSS ───
BOSSES = [("Эндер-Дракон 🐉", 420), ("Иссушитель 💀", 500), ("Варден 🌑", 620)]

async def boss_view(t, g):
    lines = [f"Урон: {g.get('dmg', 0)} • Ходов: {g.get('turns', 0)}", f"HP: {max(0, g.get('hp', 0))}/{g.get('max_hp', 1)}"]
    await send_card(t, f"🐉 РЕЙД: {clean(g.get('name', ''))}", clean(g.get("log", "Бей босса!")),
                    lines, kb_boss(), (235, 75, 95), mode="boss", extra=g)

@dp.callback_query(F.data == "boss_start")
async def cb_boss_start(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if not (g.get("type") == "boss" and g.get("hp", 0) > 0 and g.get("turns", 0) > 0):
        name, hp = random.choice(BOSSES); turns = int(cfg("boss_turns"))
        g = {"type": "boss", "name": name, "hp": hp, "max_hp": hp, "turns": turns, "dmg": 0, "log": "Рейд начался! Атакуй босса!"}
        u["game"] = g; save_u(uid, u)
    await c.answer(); await boss_view(c, g)

@dp.callback_query(F.data.in_({"boss_normal", "boss_crit", "boss_fury"}))
async def cb_boss_hit(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "boss" or g.get("hp", 0) <= 0 or g.get("turns", 0) <= 0:
        await c.answer("Рейд завершён", show_alert=True); return
    kind = c.data.split("_", 1)[1]
    if kind == "normal":
        dmg = random.randint(18, 36); g["log"] = f"⚔️ Удар: -{dmg} HP"
    elif kind == "crit":
        if random.random() < 0.35: dmg = random.randint(60, 95); g["log"] = f"💥 КРИТ! -{dmg} HP"
        else: dmg = random.randint(12, 22); g["log"] = f"💥 Крит не прошёл: -{dmg} HP"
    else:
        if u["coins"] < 40:
            await c.answer("Нужно 40 🪙", show_alert=True); return
        u["coins"] -= 40; dmg = random.randint(95, 145); g["log"] = f"⚡ ЯРОСТЬ! -{dmg} HP (-40 🪙)"
    g["hp"] -= dmg; g["dmg"] = g.get("dmg", 0) + dmg; g["turns"] -= 1
    if g["hp"] <= 0:
        rew = max(80, g["dmg"] // 2) + 120; u["coins"] += rew; u["xp"] += 250
        eco_amt = random.randint(500, 2000)
        u["vault"].append({"type": "eco", "amount": eco_amt, "label": f"💰 {eco_amt} монет за босса"})
        st = u["stats"]; st["wins"] = st.get("wins", 0) + 1; st["boss_kills"] = st.get("boss_kills", 0) + 1; u["stats"] = st
        q = get_quests(u); q["prog"]["games"] = q["prog"].get("games", 0) + 1; q["prog"]["mines"] = q["prog"].get("mines", 0) + 1
        u["game"] = {}; save_u(uid, u)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔁 Новый рейд", callback_data="boss_start")],
            [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
        ])
        await c.answer("🏆 БОСС ПОВЕРЖЕН!")
        await send_card(c, "🏆 БОСС ПОВЕРЖЕН!", clean(g["name"]),
                        [f"⚔️ Урон: {g['dmg']}", f"🪙 +{rew} бот-монет", f"💰 {eco_amt} серверных в Сокровищницу", "⭐ +250 XP"],
                        kb, (255, 190, 70)); return
    if g["turns"] <= 0:
        rew = max(30, g["dmg"] // 4); u["coins"] += rew; u["xp"] += 100
        q = get_quests(u); q["prog"]["games"] = q["prog"].get("games", 0) + 1
        u["game"] = {}; save_u(uid, u)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔁 Ещё рейд", callback_data="boss_start")],
            [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
        ])
        await c.answer("Рейд окончен")
        await send_card(c, "🏳 РЕЙД ЗАВЕРШЁН", f"{clean(g['name'])} выжил",
                        [f"⚔️ Урон: {g['dmg']}", f"🪙 +{rew} бот-монет"], kb, (180, 90, 110)); return
    u["game"] = g; save_u(uid, u)
    await c.answer(g["log"])
    await boss_view(c, g)

@dp.callback_query(F.data == "boss_finish")
async def cb_boss_fin(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "boss": await c.answer(); return
    rew = max(20, g.get("dmg", 0) // 4); u["coins"] += rew; u["game"] = {}; save_u(uid, u)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔁 Новый рейд", callback_data="boss_start")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])
    await c.answer(f"+{rew} 🪙")
    await send_card(c, "🏳 РЕЙД ЗАВЕРШЁН", "Ты отступил",
                    [f"⚔️ Урон: {g.get('dmg', 0)}", f"🪙 +{rew} бот-монет"], kb, (180, 120, 80))

# ─── WHEEL ───
ROUL_SEGS = [0, 0.5, 1, 2, 3, 5]
ROUL_W = [18, 20, 25, 18, 12, 7]

@dp.callback_query(F.data == "roul_menu")
async def cb_roul_menu(c: CallbackQuery):
    u = get_u(c.from_user.id); bet = max(10, min(u.get("bet", 25), u["coins"] or 10))
    await c.answer()
    await send_card(c, "🎰 КОЛЕСО ФОРТУНЫ", "Крути колесо и умножай ставку!",
                    [f"Ставка: {bet} 🪙", "Сектора: x0, x0.5, x1, x2, x3, x5"], kb_roul(bet), (255, 170, 60),
                    mode="wheel", extra={"segs": ROUL_SEGS, "res_idx": 2})

@dp.callback_query(F.data.in_({"rb_m", "rb_p"}))
async def cb_roul_bet(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid)
    u["bet"] = max(10, min(u.get("bet", 25) + (-10 if c.data == "rb_m" else 10), max(10, u["coins"])))
    save_u(uid, u); await c.answer(f"Ставка: {u['bet']} 🪙")
    await send_card(c, "🎰 КОЛЕСО ФОРТУНЫ", "Ставка изменена",
                    [f"Ставка: {u['bet']} 🪙", "Жми КРУТИТЬ!"], kb_roul(u["bet"]), (255, 170, 60),
                    mode="wheel", extra={"segs": ROUL_SEGS, "res_idx": 2})

@dp.callback_query(F.data == "roul_spin")
async def cb_roul_spin(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); bet = max(10, min(u.get("bet", 25), u["coins"]))
    if u["coins"] < 10:
        await c.answer("Минимум 10 🪙", show_alert=True); return
    u["coins"] -= bet
    tot = sum(ROUL_W); r = random.uniform(0, tot); up = 0; idx = 0
    for i, w in enumerate(ROUL_W):
        if up + w >= r: idx = i; break
        up += w
    mult = ROUL_SEGS[idx]; win = int(bet * mult); u["coins"] += win; u["xp"] += 80
    st = u["stats"]; st["games"] = st.get("games", 0) + 1; st["wins"] = st.get("wins", 0) + (1 if win >= bet else 0); u["stats"] = st
    q = get_quests(u); q["prog"]["games"] = q["prog"].get("games", 0) + 1
    if mult >= 3: q["prog"]["mines"] = q["prog"].get("mines", 0) + 1
    save_u(uid, u)
    await c.answer(f"Выпало x{mult:g}!")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔁 Крутить ещё", callback_data="roul_spin"), InlineKeyboardButton(text="⚙️ Ставка", callback_data="roul_menu")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])
    lines = [f"Ставка: {bet} 🪙 • Выпало: x{mult:g}", f"💰 Выигрыш: {win} 🪙", "⭐ +80 XP"]
    await send_card(c, "🎰 КОЛЕСО ФОРТУНЫ", f"Сектор x{mult:g}!", lines, kb, (255, 170, 60),
                    mode="wheel", extra={"segs": ROUL_SEGS, "res_idx": idx})

# ─── QUIZ ───
QUIZ = [
    ("Сколько алмазов на алмазный меч?", ["1", "2", "3", "4"], 1),
    ("Кто взрывается рядом с игроком?", ["Зомби", "Крипер", "Скелет", "Паук"], 1),
    ("Из чего делают незеритовый слиток?", ["Алмаз+золото", "Обломок+золото", "Обломок+железо", "Уголь+лава"], 1),
    ("Макс. высота мира 1.18+?", ["128", "256", "320", "384"], 2),
    ("Кто призывает молнии в грозу?", ["Скелет", "Ведьма", "Крипер", "Дракон"], 2),
    ("Сколько сердец у игрока?", ["5", "10", "15", "20"], 1),
    ("Чем приручить волка?", ["Мясо", "Кости", "Рыба", "Хлеб"], 1),
    ("Что даёт Спешка?", ["Быстрее копать", "Быстрее бегать", "Больше урона", "Меньше голода"], 0),
    ("Родина Эндермена?", ["Незер", "Край", "Overworld", "Атмосфера"], 1),
    ("Сколько обсидиана нужно для портала (мин.)?", ["8", "10", "12", "14"], 1),
    ("Чем добыть обсидиан?", ["Железная кирка", "Алмазная кирка", "Каменная кирка", "Золотая кирка"], 1),
    ("Что лечит от яда?", ["Молоко", "Вода", "Золотое яблоко", "Хлеб"], 0),
]

async def quiz_view(t, g):
    step = g["step"]; q, opts, _ = g["questions"][step]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{chr(65 + i)}) {o}", callback_data=f"quiz_ans_{i}")] for i, o in enumerate(opts)
    ] + [[InlineKeyboardButton(text="🏳 Выйти", callback_data="games")]])
    await send_card(t, f"🧠 ВИКТОРИНА • Вопрос {step + 1}/3", q,
                    [f"Счёт: {g['score']}/3", "Выбери правильный ответ"], kb, (100, 180, 255))

@dp.callback_query(F.data == "quiz_start")
async def cb_quiz_start(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid)
    g = {"type": "quiz", "questions": random.sample(QUIZ, 3), "step": 0, "score": 0}
    u["game"] = g; save_u(uid, u); await c.answer(); await quiz_view(c, g)

@dp.callback_query(F.data.startswith("quiz_ans_"))
async def cb_quiz_ans(c: CallbackQuery):
    idx = int(c.data.rsplit("_", 1)[1]); uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "quiz":
        await c.answer("Викторина не активна", show_alert=True); return
    step = g["step"]; q, opts, corr = g["questions"][step]
    if idx == corr:
        g["score"] += 1; await c.answer("✅ Верно!")
    else:
        await c.answer(f"❌ Неверно! Правильно: {opts[corr]}", show_alert=True)
    g["step"] += 1
    if g["step"] >= 3:
        sc = g["score"]; rew = int(cfg("quiz_reward")) * max(1, sc); u["coins"] += rew; u["xp"] += sc * 150
        st = u["stats"]; st["wins"] = st.get("wins", 0) + sc; st["games"] = st.get("games", 0) + 1; u["stats"] = st
        qst = get_quests(u); qst["prog"]["games"] = qst["prog"].get("games", 0) + 1
        u["game"] = {}; save_u(uid, u)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🧠 Ещё раз", callback_data="quiz_start")],
            [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
        ])
        await send_card(c, "🧠 ВИКТОРИНА ЗАВЕРШЕНА!", f"Правильных: {sc}/3",
                        [f"🪙 +{rew} бот-монет", f"⭐ +{sc * 150} XP"], kb, (100, 180, 255)); return
    u["game"] = g; save_u(uid, u); await quiz_view(c, g)

# ─── CRAFT ───
async def craft_render(c, g):
    res = g.get("res", {})
    res_lines = [
        f"🌲 Дерево: {res.get('wood', 0)}  🪨 Камень: {res.get('stone', 0)}",
        f"⚙️ Железо: {res.get('iron', 0)}  💎 Алмаз: {res.get('diamond', 0)}  🥇 Золото: {res.get('gold', 0)}",
    ]
    if g.get("phase") == "gather":
        lines = res_lines + [f"Ходов: {g['turns']}/{CRAFT_TURNS}", "Выбери действие:"]
        kb_rows = []
        for i, opt in enumerate(g.get("opts", [])):
            kb_rows.append([InlineKeyboardButton(
                text=f"{opt['label']} (шанс {int(opt['rate'] * 100)}%)",
                callback_data=f"craft_act_{i}"
            )])
        kb_rows.append([InlineKeyboardButton(text="🏳 Сдаться (без награды)", callback_data="craft_quit")])
        await send_card(c, "🔨 КРАФТ-МАСТЕРСКАЯ", "Добывай ресурсы и крафть!",
                        lines, InlineKeyboardMarkup(inline_keyboard=kb_rows), (200, 160, 80),
                        mode="craft", extra={"res": res, "turns": g["turns"]})
    else:
        lines = res_lines + ["Ходы кончились — выбирай предмет:"]
        kb_rows = []
        for rid, name, need, price in CRAFT_RECIPES:
            can = all(res.get(k, 0) >= v for k, v in need.items())
            if can:
                kb_rows.append([InlineKeyboardButton(
                    text=f"{name} → {price} 🪙",
                    callback_data=f"craft_make_{rid}"
                )])
        if not kb_rows:
            kb_rows.append([InlineKeyboardButton(text="😞 Нечего крафтить", callback_data="craft_quit")])
        else:
            kb_rows.append([InlineKeyboardButton(text="🏳 Пропустить", callback_data="craft_quit")])
        await send_card(c, "🔨 КРАФТ-МАСТЕРСКАЯ", "Выбирай предмет!",
                        lines, InlineKeyboardMarkup(inline_keyboard=kb_rows), (200, 160, 80),
                        mode="craft", extra={"res": res, "turns": 0})

@dp.callback_query(F.data == "craft_menu")
async def cb_craft_menu(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") == "craft":
        await c.answer("Продолжаем!")
        await craft_render(c, g); return
    now = int(datetime.now().timestamp())
    last = u["stats"].get("last_craft", 0)
    if last and now - last < CRAFT_COOLDOWN:
        left = CRAFT_COOLDOWN - (now - last)
        await c.answer(f"⏳ Отдыхай {left // 60}м {left % 60}с", show_alert=True); return
    g = {"type": "craft", "phase": "gather", "turns": CRAFT_TURNS, "res": {},
         "opts": random.sample(CRAFT_ACTIONS, 3)}
    u["game"] = g; save_u(uid, u)
    await c.answer("🔨 Вперёд к добыче!")
    await craft_render(c, g)

@dp.callback_query(F.data.startswith("craft_act_"))
async def cb_craft_act(c: CallbackQuery):
    idx = int(c.data.rsplit("_", 1)[1]); uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "craft" or g.get("phase") != "gather":
        await c.answer("Игра не активна", show_alert=True); return
    opts = g.get("opts", [])
    if idx < 0 or idx >= len(opts):
        await c.answer("Неверный выбор", show_alert=True); return
    act = opts[idx]; res = g.get("res", {})
    if random.random() < act["rate"]:
        res[act["id"]] = res.get(act["id"], 0) + act["yield"]
        msg = f"✅ +{act['yield']} {act['label']}"
    else:
        msg = f"❌ Пусто! Не нашёл {act['label']}"
    g["res"] = res; g["turns"] -= 1
    if g["turns"] <= 0:
        g["phase"] = "craft"; g["opts"] = []
    else:
        g["opts"] = random.sample(CRAFT_ACTIONS, 3)
    u["game"] = g; save_u(uid, u)
    await c.answer(msg)
    await craft_render(c, g)

@dp.callback_query(F.data.startswith("craft_make_"))
async def cb_craft_make(c: CallbackQuery):
    rid = c.data[len("craft_make_"):]; uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "craft" or g.get("phase") != "craft":
        await c.answer("Игра не активна", show_alert=True); return
    recipe = next((r for r in CRAFT_RECIPES if r[0] == rid), None)
    if not recipe:
        await c.answer("Рецепт не найден", show_alert=True); return
    _, name, need, price = recipe
    res = g.get("res", {})
    if not all(res.get(k, 0) >= v for k, v in need.items()):
        await c.answer("Не хватает ресурсов", show_alert=True); return
    u["coins"] += price; u["xp"] += max(1, price // 10)
    st = u["stats"]; st["last_craft"] = int(datetime.now().timestamp())
    st["games"] = st.get("games", 0) + 1; st["wins"] = st.get("wins", 0) + 1; u["stats"] = st
    q = get_quests(u); q["prog"]["games"] = q["prog"].get("games", 0) + 1
    u["game"] = {}; save_u(uid, u)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔨 Ещё раз (через 15 мин)", callback_data="craft_menu")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])
    await c.answer(f"Скрафчено! +{price} 🪙")
    await send_card(c, "⚒️ ПРЕДМЕТ СОЗДАН!", name,
                    [f"💰 +{price} бот-монет", f"⭐ +{max(1, price // 10)} XP"], kb, (90, 200, 130))

@dp.callback_query(F.data == "craft_quit")
async def cb_craft_quit(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "craft":
        await c.answer(); return
    u["stats"]["last_craft"] = int(datetime.now().timestamp())
    u["game"] = {}; save_u(uid, u)
    await c.answer("Сессия закрыта")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])
    await send_card(c, "🔨 КРАФТ-МАСТЕРСКАЯ", "Вышел из мастерской", ["Без награды"], kb, (150, 150, 150))

# ─── BLACKJACK ───
async def bj_render(t, g):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🃏 Взять", callback_data="bj_hit"),
         InlineKeyboardButton(text="🛑 Хватит", callback_data="bj_stand")],
        [InlineKeyboardButton(text="🏳 Сдаться (-ставка)", callback_data="bj_quit")],
    ])
    lines = [
        f"Ты: {bj_fmt(g['player'])} = {bj_val(g['player'])}",
        f"Дилер: {bj_fmt(g['dealer'], hide=True)}",
        f"Ставка: {g['bet']} 🪙",
    ]
    await send_card(t, "🃏 БЛЭКДЖЕК", "Твой ход", lines, kb, (60, 180, 90))

@dp.callback_query(F.data == "bj_menu")
async def cb_bj_menu(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") == "bj" and g.get("phase") == "play":
        await c.answer("Партия идёт!"); await bj_render(c, g); return
    if u["coins"] < 10:
        await c.answer("Минимум 10 🪙", show_alert=True); return
    bet = max(10, min(u.get("bet", 25), u["coins"]))
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➖ -10", callback_data="bj_bet_m"),
         InlineKeyboardButton(text=f"Ставка: {bet} 🪙", callback_data="noop"),
         InlineKeyboardButton(text="➕ +10", callback_data="bj_bet_p")],
        [InlineKeyboardButton(text="🃏 РАЗДАТЬ", callback_data="bj_deal")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])
    await c.answer()
    await send_card(c, "🃏 БЛЭКДЖЕК", "Цель — 21 или ближе к 21, чем дилер",
                    [f"Ставка: {bet} 🪙", "Дилер стоит на 17", "Блэкджек (2 карты = 21) = x2.5", "Победа = x2, ничья = возврат"],
                    kb, (60, 180, 90))

@dp.callback_query(F.data.in_({"bj_bet_m", "bj_bet_p"}))
async def cb_bj_bet(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid)
    u["bet"] = max(10, min(u.get("bet", 25) + (-10 if c.data == "bj_bet_m" else 10), max(10, u["coins"])))
    save_u(uid, u); await c.answer(f"Ставка: {u['bet']} 🪙")
    await cb_bj_menu(c)

@dp.callback_query(F.data == "bj_deal")
async def cb_bj_deal(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") == "bj" and g.get("phase") == "play":
        await c.answer("Партия идёт!"); return
    bet = max(10, min(u.get("bet", 25), u["coins"]))
    if u["coins"] < bet:
        await c.answer(f"Не хватает {bet - u['coins']} 🪙", show_alert=True); return
    u["coins"] -= bet
    deck = bj_deck()
    pl = [deck.pop(), deck.pop()]; dl = [deck.pop(), deck.pop()]
    g = {"type": "bj", "phase": "play", "bet": bet, "player": pl, "dealer": dl, "deck": deck}
    if bj_val(pl) == 21:
        payout = int(bet * 2.5); u["coins"] += payout
        st = u["stats"]; st["wins"] = st.get("wins", 0) + 1; st["games"] = st.get("games", 0) + 1; u["stats"] = st
        q = get_quests(u); q["prog"]["games"] = q["prog"].get("games", 0) + 1
        u["game"] = {}; save_u(uid, u)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🃏 Ещё", callback_data="bj_menu")],
            [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
        ])
        await c.answer("🎉 БЛЭКДЖЕК!")
        await send_card(c, "🃏 БЛЭКДЖЕК!", "21 с двух карт!",
                        [f"Ты: {bj_fmt(pl)}", f"Дилер: {bj_fmt(dl)}", f"💰 +{payout} 🪙 (x2.5)"],
                        kb, (255, 200, 60)); return
    u["game"] = g
    st = u["stats"]; st["games"] = st.get("games", 0) + 1; u["stats"] = st
    save_u(uid, u)
    await c.answer("Карты розданы!")
    await bj_render(c, g)

@dp.callback_query(F.data == "bj_hit")
async def cb_bj_hit(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "bj" or g.get("phase") != "play":
        await c.answer("Игра не активна", show_alert=True); return
    if not g["deck"]:
        await c.answer("Колода пуста"); return
    g["player"].append(g["deck"].pop())
    v = bj_val(g["player"])
    if v > 21:
        u["game"] = {}; save_u(uid, u)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🃏 Ещё", callback_data="bj_menu")],
            [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
        ])
        await c.answer("💥 Перебор!")
        await send_card(c, "💥 ПЕРЕБОР!", f"{v} — перебор",
                        [f"Ты: {bj_fmt(g['player'])}", f"Дилер: {bj_fmt(g['dealer'])}", f"Потеряно: {g['bet']} 🪙"],
                        kb, (240, 70, 80)); return
    u["game"] = g; save_u(uid, u)
    await c.answer(f"Взял карту, у тебя {v}")
    await bj_render(c, g)

@dp.callback_query(F.data == "bj_stand")
async def cb_bj_stand(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "bj" or g.get("phase") != "play":
        await c.answer("Игра не активна", show_alert=True); return
    while bj_val(g["dealer"]) < 17 and g["deck"]:
        g["dealer"].append(g["deck"].pop())
    pv = bj_val(g["player"]); dv = bj_val(g["dealer"]); bet = g["bet"]
    if dv > 21 or pv > dv:
        payout = bet * 2; u["coins"] += payout
        st = u["stats"]; st["wins"] = st.get("wins", 0) + 1; u["stats"] = st
        result = f"🏆 ПОБЕДА! +{payout} 🪙 (чистая +{payout - bet})"; acc = (90, 200, 130)
    elif pv == dv:
        u["coins"] += bet
        result = f"🤝 НИЧЬЯ! Возврат {bet} 🪙"; acc = (180, 180, 60)
    else:
        result = f"💀 ПОРАЖЕНИЕ! -{bet} 🪙"; acc = (240, 70, 80)
    q = get_quests(u); q["prog"]["games"] = q["prog"].get("games", 0) + 1
    u["game"] = {}; save_u(uid, u)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🃏 Ещё", callback_data="bj_menu")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])
    await c.answer("Хватит")
    await send_card(c, "🃏 РЕЗУЛЬТАТ", result,
                    [f"Ты: {bj_fmt(g['player'])} = {pv}", f"Дилер: {bj_fmt(g['dealer'])} = {dv}"],
                    kb, acc)

@dp.callback_query(F.data == "bj_quit")
async def cb_bj_quit(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid); g = u.get("game") or {}
    if g.get("type") != "bj" or g.get("phase") != "play":
        await c.answer(); return
    u["game"] = {}; save_u(uid, u)
    await c.answer("Сдался, ставка потеряна")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🃏 Ещё", callback_data="bj_menu")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])
    await send_card(c, "🏳 СДАЛСЯ", f"Потеряно {g['bet']} 🪙",
                    [f"Ты: {bj_fmt(g['player'])}", f"Дилер: {bj_fmt(g['dealer'])}"],
                    kb, (150, 150, 150))

# ─── ROULETTE (COLOR) ───
@dp.callback_query(F.data == "roulette_menu")
async def cb_roulette_menu(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid)
    if u["coins"] < 10:
        await c.answer("Минимум 10 🪙", show_alert=True); return
    bet = max(10, min(u.get("bet", 25), u["coins"]))
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➖ -10", callback_data="rl_bet_m"),
         InlineKeyboardButton(text=f"Ставка: {bet} 🪙", callback_data="noop"),
         InlineKeyboardButton(text="➕ +10", callback_data="rl_bet_p")],
        [InlineKeyboardButton(text="🔴 КРАСНОЕ (x2)", callback_data="rl_red"),
         InlineKeyboardButton(text="⚫ ЧЁРНОЕ (x2)", callback_data="rl_black")],
        [InlineKeyboardButton(text="🟢 ЗЕРО (x14)", callback_data="rl_green")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])
    await c.answer()
    await send_card(c, "🎡 РУЛЕТКА", "37 чисел (0-36): ставь на цвет",
                    [f"Ставка: {bet} 🪙", "🔴 Красное — чётное, x2",
                     "⚫ Чёрное — нечётное, x2", "🟢 Зеро — 0, x14"],
                    kb, (200, 60, 90))

@dp.callback_query(F.data.in_({"rl_bet_m", "rl_bet_p"}))
async def cb_rl_bet(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid)
    u["bet"] = max(10, min(u.get("bet", 25) + (-10 if c.data == "rl_bet_m" else 10), max(10, u["coins"])))
    save_u(uid, u); await c.answer(f"Ставка: {u['bet']} 🪙")
    await cb_roulette_menu(c)

@dp.callback_query(F.data.in_({"rl_red", "rl_black", "rl_green"}))
async def cb_rl_spin(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid)
    bet = max(10, min(u.get("bet", 25), u["coins"]))
    if u["coins"] < bet:
        await c.answer(f"Не хватает {bet - u['coins']} 🪙", show_alert=True); return
    color = c.data.split("_", 1)[1]
    num = random.randint(0, 36)
    res_color = "green" if num == 0 else ("red" if num % 2 == 0 else "black")
    mult = 0
    if res_color == color:
        mult = 14 if color == "green" else 2
    u["coins"] -= bet
    payout = int(bet * mult)
    if payout > 0:
        u["coins"] += payout
        st = u["stats"]; st["wins"] = st.get("wins", 0) + 1; u["stats"] = st
    st = u["stats"]; st["games"] = st.get("games", 0) + 1; u["stats"] = st
    q = get_quests(u); q["prog"]["games"] = q["prog"].get("games", 0) + 1
    save_u(uid, u)
    col_emoji = {"red": "🔴", "black": "⚫", "green": "🟢"}[res_color]
    win_txt = f"🏆 Выигрыш: +{payout} 🪙 (x{mult})" if payout > 0 else f"💀 Проигрыш: -{bet} 🪙"
    acc = (90, 200, 130) if payout > 0 else (240, 70, 80)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎡 Ещё", callback_data="roulette_menu")],
        [InlineKeyboardButton(text="🔙 К играм", callback_data="games")],
    ])
    await c.answer(f"Выпало {num} {col_emoji}")
    await send_card(c, "🎡 РУЛЕТКА", f"Выпало: {num} {col_emoji}",
                    [f"Твой выбор: {color}", win_txt, f"💰 Баланс: {u['coins']} 🪙"],
                    kb, acc)

# ─── QUESTS CLAIM ───
@dp.callback_query(F.data.startswith("qclaim_"))
async def cb_qclaim(c: CallbackQuery):
    key = c.data.split("_", 1)[1]; uid = c.from_user.id; u = get_u(uid); q = get_quests(u)
    d = {k: (ttl, tg, rc, rx) for k, ttl, tg, rc, rx in QUEST_DEFS}.get(key)
    if not d: await c.answer(); return
    ttl, tgt, rc, rx = d
    if q["prog"].get(key, 0) < tgt or key in q["claimed"]:
        await c.answer("Квест ещё не выполнен", show_alert=True); return
    q["claimed"].append(key); u["coins"] += rc; u["xp"] += rx; save_u(uid, u)
    await c.answer(f"Награда: +{rc} 🪙, +{rx} XP!")
    await show_quests(c)

# ─── CHANNEL SUB ───
async def check_sub(uid):
    try:
        m = await bot.get_chat_member(f"@{CHANNEL}", uid)
        return m.status in ("creator", "administrator", "member") or (m.status == "restricted" and bool(getattr(m, "is_member", False)))
    except Exception as e:
        print("[SUB CHECK]", e); return None

@dp.callback_query(F.data.in_({"sub_check", "sub_manual"}))
async def cb_sub_check(c: CallbackQuery):
    uid = c.from_user.id; u = get_u(uid)
    if u.get("sub_bonus"):
        await c.answer("Бонус за подписку уже получен ✅", show_alert=True); return
    ok = await check_sub(uid)
    if ok is False:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📢 Подписаться на @enworu", url=CHANNEL_URL)],
            [InlineKeyboardButton(text="🔄 Проверить снова", callback_data="sub_check")],
            [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
        ])
        await c.answer("Ты ещё не подписан!", show_alert=True)
        await c.message.answer("📢 Подпишись на <b>@enworu</b>, затем нажми «Проверить снова»!", reply_markup=kb, parse_mode="HTML"); return
    if ok is None and c.data == "sub_check":
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📢 Открыть @enworu", url=CHANNEL_URL)],
            [InlineKeyboardButton(text="✅ Я подписался (подтвердить)", callback_data="sub_manual")],
            [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
        ])
        await c.answer("Ручная проверка")
        await c.message.answer("Бот не может проверить подписку автоматически (добавь бота админом в @enworu).\n\nПодпишись и нажми «Я подписался».", reply_markup=kb); return
    bonus, item, amt = int(cfg("channel_bonus")), cfg("channel_item"), int(cfg("channel_amt"))
    u["sub_bonus"] = 1; u["coins"] += bonus; u["xp"] += 200
    u["vault"].append({"type": "item", "item": item, "amount": amt, "label": f"🎁 Бонус за @{CHANNEL}"})
    q = get_quests(u); q["prog"]["sub"] = q["prog"].get("sub", 0) + 1
    save_u(uid, u)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏆 Сокровищница", callback_data="vault")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
    ])
    await c.answer("Бонус выдан!")
    await send_card(c, "📢 СПАСИБО ЗА ПОДПИСКУ!", f"Канал @{CHANNEL}",
                    [f"🪙 +{bonus} бот-монет", f"🎁 +{item} x{amt} → в Сокровищницу", "⭐ +200 XP"],
                    kb, (70, 170, 255), footer=f"t.me/{CHANNEL} • {SERVER}")

# ─── PROMO / HELP ───
@dp.message(Command("promo"))
async def cmd_promo(m: Message):
    parts = (m.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await m.answer("Использование: <code>/promo КОД</code>", parse_mode="HTML"); return
    code = parts[1].strip().upper(); uid = m.from_user.id
    with db() as c:
        pr = c.execute("SELECT * FROM promos WHERE code=?", (code,)).fetchone()
        if not pr: await m.answer("❌ Промокод не найден."); return
        if pr["max_uses"] and pr["uses"] >= pr["max_uses"]: await m.answer("❌ Исчерпан."); return
        used = c.execute("SELECT 1 FROM promo_used WHERE code=? AND tg_id=?", (code, uid)).fetchone()
        if used: await m.answer("❌ Уже активирован."); return
        c.execute("INSERT INTO promo_used(code,tg_id) VALUES(?,?)", (code, uid))
        c.execute("UPDATE promos SET uses=uses+1 WHERE code=?", (code,)); c.commit()
    u = get_u(uid); u["coins"] += pr["coins"]; u["xp"] += pr["xp"]; save_u(uid, u)
    await m.answer(f"✅ Промокод <b>{code}</b> активирован!\n🪙 +{pr['coins']} • ⭐ +{pr['xp']} XP", parse_mode="HTML")

async def show_help(t):
    lines = [
        "🎮 Игры: Шахта, Босс, Колесо, Викторина, Крафт, Блэкджек, Рулетка",
        "📦 Кейсы: 3 тира с наградами сервера",
        "🛒 Магазин: монеты, энергики, киты, ключи, промокоды, разбан/размут",
        "🏆 Сокровищница: забираешь награды в Minecraft",
        "📢 Подписка @enworu = бонус",
        f"🌐 {SITE} • {SERVER} • {APP_LINK}",
        "🔑 /promo КОД — промокод",
    ]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 @enworu", url=CHANNEL_URL), InlineKeyboardButton(text="🌐 Сайт", url="https://www.enwo.ru")],
        [InlineKeyboardButton(text="🛒 Магазин", callback_data="shop"), InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
    ])
    await send_card(t, "ℹ️ ПОМОЩЬ", "ENERGY WORLD • Minecraft 1.21.11",
                    lines, kb, (90, 160, 255), footer=f"mc.enwo.ru • www.enwo.ru • t.me/{CHANNEL}")

# ─── ADMIN ───
async def adm_panel(t):
    with db() as c:
        users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        coins = c.execute("SELECT COALESCE(SUM(coins),0) FROM users").fetchone()[0]
        vaults = c.execute("SELECT COUNT(*) FROM users WHERE vault!='[]' AND vault!=''").fetchone()[0]
        purchases = c.execute("SELECT COUNT(*) FROM purchases").fetchone()[0]
    lines = [
        f"👥 Пользователей: {users}", f"🪙 Бот-монет в системе: {coins}",
        f"🏆 С наградами: {vaults}", f"🛒 Покупок: {purchases}",
        f"🛠 Тех. работы: {'ВКЛ' if cfg('maintenance') else 'ВЫКЛ'}",
    ]
    await send_card(t, "👑 АДМИН-ПАНЕЛЬ", "Управление ботом, магазином и экономикой",
                    lines, kb_admin(), (255, 190, 70), footer=f"Админ ID: {sorted(ADMIN_IDS)}")

async def ask_adm(c: CallbackQuery, state: FSMContext, act: str, prompt: str):
    await state.set_state(AdmFSM.wait); await state.update_data(act=act)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data="adm_cancel")]])
    await c.message.answer(f"✏️ <b>{prompt}</b>", reply_markup=kb, parse_mode="HTML")
    await c.answer()

@dp.callback_query(F.data == "adm_cancel")
async def cb_adm_cancel(c: CallbackQuery, state: FSMContext):
    await state.clear(); await c.answer("Отменено"); await adm_panel(c)

@dp.callback_query(F.data.startswith("adm_"))
async def cb_adm(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        await c.answer("⛔ Нет доступа", show_alert=True); return
    d = c.data; uid = c.from_user.id
    if d == "adm_stats":
        with db() as conn:
            rows = conn.execute("SELECT COUNT(*),COALESCE(SUM(coins),0),COALESCE(SUM(xp),0) FROM users").fetchone()
            promos = conn.execute("SELECT COUNT(*) FROM promos").fetchone()[0]
            buys = conn.execute("SELECT COUNT(*) FROM purchases").fetchone()[0]
        await c.answer()
        await c.message.answer(f"📊 <b>Статистика</b>\n👥 Юзеров: {rows[0]}\n🪙 Монет: {rows[1]}\n⭐ XP: {rows[2]}\n📦 Промокодов: {promos}\n🛒 Покупок: {buys}", parse_mode="HTML"); return
    if d in ("adm_self_100", "adm_self_500", "adm_self_1000"):
        amt = int(d.rsplit("_", 1)[1]); u = get_u(uid); u["coins"] += amt; save_u(uid, u)
        await c.answer(f"+{amt} 🪙"); await adm_panel(c); return
    if d == "adm_self_xp":
        u = get_u(uid); u["xp"] += 500; save_u(uid, u); await c.answer("+500 XP"); await adm_panel(c); return
    if d == "adm_self_item":
        u = get_u(uid); u["vault"].append({"type": "eco", "amount": 5000, "label": "💰 5000 монет (админ)"}); save_u(uid, u)
        await c.answer("+5000 серверных монет в Сокровищницу"); await adm_panel(c); return
    if d == "adm_econ":
        await c.answer()
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Изменить параметр", callback_data="adm_input_setting")],
            [InlineKeyboardButton(text=f"daily_base = {cfg('daily_base')}", callback_data="adm_set_daily_base"), InlineKeyboardButton(text=f"channel_bonus = {cfg('channel_bonus')}", callback_data="adm_set_channel_bonus")],
            [InlineKeyboardButton(text=f"case_common = {cfg('case_common')}", callback_data="adm_set_case_common"), InlineKeyboardButton(text=f"case_epic = {cfg('case_epic')}", callback_data="adm_set_case_epic")],
            [InlineKeyboardButton(text=f"case_legend = {cfg('case_legend')}", callback_data="adm_set_case_legend"), InlineKeyboardButton(text=f"quiz_reward = {cfg('quiz_reward')}", callback_data="adm_set_quiz_reward")],
            [InlineKeyboardButton(text=f"mines_tnt = {cfg('mines_tnt')}", callback_data="adm_set_mines_tnt"), InlineKeyboardButton(text=f"boss_turns = {cfg('boss_turns')}", callback_data="adm_set_boss_turns")],
            [InlineKeyboardButton(text=f"announce_rcon = {cfg('announce_rcon')}", callback_data="adm_set_announce_rcon"), InlineKeyboardButton(text="🔙 Админка", callback_data="adm_home")],
        ])
        await c.message.answer("⚙️ <b>Экономика</b>", reply_markup=kb, parse_mode="HTML"); return
    if d == "adm_shop":
        await c.answer()
        with db() as conn:
            cats = conn.execute("SELECT DISTINCT category FROM shop_items").fetchall()
        kb = [[InlineKeyboardButton(text=f"📁 {r[0]}", callback_data=f"adm_shopcat_{r[0]}")] for r in cats]
        kb.append([InlineKeyboardButton(text="➕ Добавить товар", callback_data="adm_input_additem")])
        kb.append([InlineKeyboardButton(text="🔙 Админка", callback_data="adm_home")])
        await c.message.answer("🛒 <b>Магазин</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML"); return
    if d.startswith("adm_shopcat_"):
        cat = d[len("adm_shopcat_"):]; await c.answer()
        with db() as conn:
            items = conn.execute("SELECT * FROM shop_items WHERE category=? ORDER BY id", (cat,)).fetchall()
        kb = [[InlineKeyboardButton(text=f"{'✅' if it['active'] else '⛔'} {it['name']} — {it['price']} 🪙", callback_data=f"adm_shop_item_{it['id']}")] for it in items]
        kb.append([InlineKeyboardButton(text="🔙 К категориям", callback_data="adm_shop")])
        await c.message.answer(f"📁 <b>{cat}</b>\nТоваров: {len(items)}", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML"); return
    if d.startswith("adm_shop_item_"):
        iid = int(d[len("adm_shop_item_"):]); await c.answer()
        with db() as conn:
            it = conn.execute("SELECT * FROM shop_items WHERE id=?", (iid,)).fetchone()
        if not it: return
        txt = f"<b>{it['emoji']} {it['name']}</b>\nКатегория: {it['category']}\nЦена: {it['price']} 🪙\nНаграда: <code>{it['reward']}</code>\nЛимит: {it['limit_per_user'] or '∞'}\nАктивен: {'да' if it['active'] else 'нет'}"
        await c.message.answer(txt, reply_markup=kb_adm_shop_item(iid, it['active']), parse_mode="HTML"); return
    if d.startswith("adm_shop_toggle_"):
        iid = int(d[len("adm_shop_toggle_"):])
        with db() as conn:
            it = conn.execute("SELECT active FROM shop_items WHERE id=?", (iid,)).fetchone()
            if it: conn.execute("UPDATE shop_items SET active=? WHERE id=?", (0 if it["active"] else 1, iid)); conn.commit()
        await c.answer("Ок"); await adm_panel(c); return
    if d.startswith("adm_shop_del_"):
        iid = int(d[len("adm_shop_del_"):])
        with db() as conn:
            conn.execute("DELETE FROM shop_items WHERE id=?", (iid,)); conn.commit()
        await c.answer("Удалено"); await adm_panel(c); return
    if d.startswith("adm_shop_price_"):
        iid = int(d[len("adm_shop_price_"):])
        await ask_adm(c, state, f"shopprice:{iid}", "Новая цена в бот-монетах:"); return
    if d == "adm_input_additem":
        await ask_adm(c, state, "additem",
            "Формат: <code>категория|название|эмодзи|цена|тип|параметр|лимит</code>\n"
            "Типы: eco / p / kit / dc / unban / unmute / promo\n"
            "Пример: <code>kits|Кит новый|🎒|250|kit|default|0</code>"); return
    if d == "adm_pools":
        await c.answer()
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✏️ daily JSON", callback_data="adm_input_daily")],
            [InlineKeyboardButton(text="✏️ cases JSON", callback_data="adm_input_cases")],
            [InlineKeyboardButton(text="🔙 Админка", callback_data="adm_home")],
        ])
        await c.message.answer("🎁 <b>Пулы наград</b>\nФормат: {type, amount/points, label, w}", reply_markup=kb, parse_mode="HTML"); return
    if d == "adm_admins":
        with db() as conn: adb = [r[0] for r in conn.execute("SELECT tg_id FROM admins").fetchall()]
        await c.answer()
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить", callback_data="adm_input_addadm")],
            [InlineKeyboardButton(text="➖ Удалить", callback_data="adm_input_deladm")],
            [InlineKeyboardButton(text="🔙 Админка", callback_data="adm_home")],
        ])
        await c.message.answer(f"👑 <b>Админы</b>\nОсновной: {sorted(ADMIN_IDS)}\nВ БД: {adb}", reply_markup=kb, parse_mode="HTML"); return
    if d == "adm_maint":
        set_cfg("maintenance", 0 if cfg("maintenance") else 1); await c.answer("Переключено"); await adm_panel(c); return
    if d == "adm_reset_cd":
        with db() as conn:
            conn.execute("UPDATE users SET last_daily=NULL, last_game=NULL"); conn.commit()
        await c.answer("Кулдауны сброшены"); await adm_panel(c); return
    if d == "adm_home":
        await c.answer(); await adm_panel(c); return
    if d.startswith("adm_set_"):
        key = d[len("adm_set_"):]
        if key in DEF_SETTINGS and key != "maintenance":
            if key == "announce_rcon": set_cfg(key, 0 if cfg(key) else 1)
            else: set_cfg(key, int(cfg(key)) + 10)
        await c.answer("Изменено"); await adm_panel(c); return
    if d == "adm_input_setting": await ask_adm(c, state, "setting", "Введи: <code>ключ значение</code>"); return
    if d == "adm_input_give": await ask_adm(c, state, "give", "Формат: <code>ID coins 500</code> / <code>ID xp 500</code> / <code>ID eco 5000</code> / <code>ID p 1000</code> / <code>ID kit default</code> / <code>ID dc free 1</code>"); return
    if d == "adm_input_promo": await ask_adm(c, state, "promo", "Формат: <code>КОД монеты xp макс_использований</code>"); return
    if d == "adm_input_bcast": await ask_adm(c, state, "bcast", "Текст рассылки (HTML можно):"); return
    if d == "adm_input_rcon": await ask_adm(c, state, "rcon", "RCON-команда:"); return
    if d == "adm_input_daily": await ask_adm(c, state, "dailyjson", "JSON-массив ежедневного пула:"); return
    if d == "adm_input_cases": await ask_adm(c, state, "casesjson", "JSON {common:[], epic:[], legend:[]}:"); return
    if d == "adm_input_addadm": await ask_adm(c, state, "addadm", "TG ID нового админа:"); return
    if d == "adm_input_deladm": await ask_adm(c, state, "deladm", "TG ID для удаления:"); return
    await c.answer()

@dp.message(AdmFSM.wait)
async def adm_input(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id): await state.clear(); return
    data = await state.get_data(); act = data.get("act"); text = (m.text or "").strip()
    try:
        if act == "setting":
            k, v = text.split(maxsplit=1)
            if k not in DEF_SETTINGS: raise ValueError("Неизвестный ключ")
            vv = json.loads(v) if v in ("true", "false") or v.replace("-", "").isdigit() else v
            set_cfg(k, int(vv) if isinstance(vv, str) and vv.lstrip("-").isdigit() else vv)
            await m.answer(f"✅ {k} = {cfg(k)}")
        elif act == "give":
            parts = text.split(); tid = int(parts[0]); typ = parts[1].lower(); u = get_u(tid)
            if typ == "coins": u["coins"] += int(parts[2]); msg = f"+{parts[2]} 🪙"
            elif typ == "xp": u["xp"] += int(parts[2]); msg = f"+{parts[2]} XP"
            elif typ == "eco":
                if not u.get("nick"): raise ValueError("Нет ника")
                amt = int(parts[2]); await rcon(f"eco give {u['nick']} {amt}"); msg = f"+{amt} серверных монет"
            elif typ == "p":
                if not u.get("nick"): raise ValueError("Нет ника")
                amt = int(parts[2]); await rcon(f"p give {u['nick']} {amt}"); msg = f"+{amt} энергиков"
            elif typ == "kit":
                if not u.get("nick"): raise ValueError("Нет ника")
                await rcon(f"kit {parts[2]} {u['nick']}"); msg = f"кит {parts[2]}"
            elif typ == "dc":
                if not u.get("nick"): raise ValueError("Нет ника")
                amt = int(parts[3]) if len(parts) > 3 else 1
                await rcon(f"dc givekey {u['nick']} {parts[2]} {amt}"); msg = f"ключ {parts[2]} x{amt}"
            else: raise ValueError("Тип: coins/xp/eco/p/kit/dc")
            save_u(tid, u); await m.answer(f"✅ Пользователю {tid}: {msg}")
        elif act == "promo":
            parts = text.split(); code = parts[0].upper(); coins, xp = int(parts[1]), int(parts[2]); mx = int(parts[3]) if len(parts) > 3 else 0
            with db() as c:
                c.execute("INSERT OR REPLACE INTO promos(code,coins,xp,uses,max_uses) VALUES(?,?,?,0,?)", (code, coins, xp, mx)); c.commit()
            await m.answer(f"✅ Промокод <code>{code}</code>: +{coins}🪙 +{xp}XP", parse_mode="HTML")
        elif act == "bcast":
            with db() as c: ids = [r[0] for r in c.execute("SELECT tg_id FROM users").fetchall()]
            sent = 0
            for i in ids:
                try: await bot.send_message(i, text, parse_mode="HTML"); sent += 1; await asyncio.sleep(0.04)
                except Exception: pass
            await m.answer(f"✅ Рассылка: {sent}/{len(ids)}")
        elif act == "rcon":
            res = await rcon(text); await m.answer(f"🔧 RCON:\n<code>{html.escape(res[:3500] or 'OK')}</code>", parse_mode="HTML")
        elif act in ("dailyjson", "casesjson"):
            obj = json.loads(text)
            if act == "dailyjson" and not isinstance(obj, list): raise ValueError("Нужен массив")
            if act == "casesjson" and not isinstance(obj, dict): raise ValueError("Нужен объект")
            set_cfg("pool_daily" if act == "dailyjson" else "pool_cases", obj)
            await m.answer("✅ Пулы сохранены")
        elif act in ("addadm", "deladm"):
            tid = int(text)
            with db() as c:
                if act == "addadm": c.execute("INSERT OR IGNORE INTO admins(tg_id) VALUES(?)", (tid,))
                else: c.execute("DELETE FROM admins WHERE tg_id=?", (tid,))
                c.commit()
            await m.answer("✅ Готово")
        elif act == "additem":
            parts = [p.strip() for p in text.split("|")]
            if len(parts) < 6: raise ValueError("Нужно 7 полей через |")
            cat, name, emoji, price, typ, param = parts[0], parts[1], parts[2], int(parts[3]), parts[4].lower(), parts[5]
            lim = int(parts[6]) if len(parts) > 6 and parts[6].isdigit() else 0
            rw = {"type": typ}
            if typ == "eco": rw["amount"] = int(param)
            elif typ == "p": rw["amount"] = int(param)
            elif typ == "kit": rw["kit"] = param
            elif typ == "dc": rw["key"] = param; rw["amount"] = 1
            elif typ == "promo":
                code, pct = (param.split(":") + ["20"])[:2]; rw["code"] = code.upper(); rw["percent"] = int(pct)
            elif typ in ("unban", "unmute"): pass
            else: raise ValueError("Неизвестный тип")
            with db() as c:
                c.execute("INSERT INTO shop_items(category,name,emoji,price,reward,limit_per_user,description) VALUES(?,?,?,?,?,?,?)",
                          (cat, name, emoji, price, json.dumps(rw, ensure_ascii=False), lim, "")); c.commit()
            await m.answer(f"✅ Товар добавлен в {cat}")
        elif act.startswith("shopprice:"):
            iid = int(act.split(":")[1]); newp = int(text)
            with db() as c:
                c.execute("UPDATE shop_items SET price=? WHERE id=?", (newp, iid)); c.commit()
            await m.answer(f"✅ Цена: {newp} 🪙")
    except Exception as e:
        await m.answer(f"❌ Ошибка: <code>{html.escape(str(e))}</code>", parse_mode="HTML")
    await state.clear()
    await m.answer("👑 /admin — снова открыть панель")

@dp.message(Command("admin"))
async def cmd_admin(m: Message):
    if not is_admin(m.from_user.id):
        await m.answer("⛔ Только для админов."); return
    await adm_panel(m)

# ─── BOTTOM MENU ───
@dp.message(F.text == "🎮 Игры")
async def t_games(m: Message):
    lines = ["⛏ Шахта Дракона", "🐉 Битва с Боссом", "🎰 Колесо Фортуны", "🧠 Викторина",
             "🔨 Крафт-мастерская", "🃏 Блэкджек", "🎡 Рулетка"]
    await send_card(m, "🎮 ИГРОВОЙ ЦЕНТР", "Жми кнопку ниже", lines, kb_games(), (110, 100, 255))

@dp.message(F.text == "🛒 Магазин")
async def t_shop(m: Message): await show_shop(m)

@dp.message(F.text == "🎁 Ежедневно")
async def t_daily(m: Message): await show_daily(m)

@dp.message(F.text == "📦 Кейсы")
async def t_cases(m: Message): await show_cases(m)

@dp.message(F.text == "🗡 Квесты")
async def t_quests(m: Message): await show_quests(m)

@dp.message(F.text == "🏆 Сокровищница")
async def t_vault(m: Message): await show_vault(m)

@dp.message(F.text == "👤 Профиль")
async def t_profile(m: Message): await show_profile(m)

@dp.message(F.text == "📢 Канал @enworu")
async def t_channel(m: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Открыть @enworu", url=CHANNEL_URL)],
        [InlineKeyboardButton(text="🎁 Забрать бонус за подписку", callback_data="sub_check")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="main_menu")],
    ])
    txt = (f"⚡ <b>ENERGYWORLD — Minecraft сервер 1.21.11</b>\n\n"
           f"🌐 Сайт: {SITE}\n🎮 Сервер: {SERVER}\n📢 Канал: @{CHANNEL}\n"
           f"📱 Бот: {APP_LINK}\n\n"
           f"Подпишись на канал и получи <b>+{cfg('channel_bonus')} 🪙 и предмет в Сокровищницу</b>!")
    await m.answer(txt, reply_markup=kb, parse_mode="HTML")

@dp.message(F.text == "🔗 Привязать ник")
async def t_link(m: Message, state: FSMContext):
    await m.answer("Введи Minecraft-ник (3–16 символов, латиница/цифры/_):", reply_markup=kb_back())
    await state.set_state(NickFSM.wait)

@dp.message(F.text == "ℹ️ Помощь")
async def t_help(m: Message): await show_help(m)

@dp.message(F.text == "👑 Админка")
async def t_admin(m: Message):
    if not is_admin(m.from_user.id):
        await m.answer("⛔ Нет доступа"); return
    await adm_panel(m)

@dp.message()
async def fallback(m: Message):
    if m.text and not m.text.startswith("/"):
        await m.answer("Не понял. Используй кнопки меню снизу 👇 или /help", reply_markup=bottom_kb(m.from_user.id))

@dp.callback_query(F.data == "noop")
async def cb_noop(c: CallbackQuery): await c.answer()

# ─── STARTUP ───
async def main():
    global BOT_USERNAME
    init_db()
    try:
        me = await bot.get_me(); BOT_USERNAME = me.username or BOT_USERNAME
    except Exception as e:
        print("[ME]", e)
    print(f"[DB] {DB_PATH}\n[PIL] {PIL_OK}\n[BOT] Polling...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())