import aiosqlite
from config import DB_PATH

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          user_id INTEGER PRIMARY KEY, username TEXT, balance INTEGER NOT NULL DEFAULT 0,
          referred_by INTEGER, referral_paid INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS payments(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, amount REAL,
          coins INTEGER, trx TEXT, status TEXT DEFAULT 'pending');
        CREATE TABLE IF NOT EXISTS orders(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, service TEXT,
          details TEXT, cost INTEGER, status TEXT DEFAULT 'pending');
        """)
        await db.commit()

async def run(q, args=()):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(q, args); await db.commit(); return cur.lastrowid
async def get(q, args=()):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(q, args); return await cur.fetchone()
async def many(q, args=()):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(q, args); return await cur.fetchall()
async def setting(k, default=""):
    r = await get("SELECT value FROM settings WHERE key=?", (k,))
    return r[0] if r else default
async def set_setting(k,v):
    await run("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(k,str(v)))
