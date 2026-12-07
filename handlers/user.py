from aiogram import Router, F, Bot
from aiogram.types import Message
from aiogram.filters import CommandStart
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.utils.deep_linking import create_start_link
from config import ADMIN_IDS, REFERRAL_BONUS
from database import run, get, many, setting
from keyboards import user_keyboard, services_keyboard

router=Router()
SERVICE_COSTS={"Content Strategy":300,"Campaign Planning":250,"Profile Design":250,"Logo Design":500,"Thumbnail Design":250,"Video Editing":800}
class Flow(StatesGroup):
    order_details=State(); pay_amount=State(); pay_trx=State()

@router.message(CommandStart())
async def start(m:Message, bot:Bot):
    parts=m.text.split(maxsplit=1); ref=int(parts[1]) if len(parts)>1 and parts[1].isdigit() else None
    old=await get("SELECT user_id FROM users WHERE user_id=?",(m.from_user.id,))
    if not old:
        await run("INSERT INTO users(user_id,username,referred_by) VALUES(?,?,?)",(m.from_user.id,m.from_user.username or "",ref if ref and ref!=m.from_user.id else None))
    await m.answer("✨ <b>ARX DIGITAL CAMPAIGN & CREATIVE SERVICES</b>\nChoose an option below. We provide legitimate campaign planning and creative work only. Never send passwords or OTPs.",reply_markup=user_keyboard(m.from_user.id in ADMIN_IDS))

@router.message(F.text=="🏠 Main Menu")
@router.message(F.text=="⬅️ Main Menu")
async def home(m:Message,s: FSMContext):
    await s.clear(); await m.answer("🏠 Main Menu",reply_markup=user_keyboard(m.from_user.id in ADMIN_IDS))

@router.message(F.text=="📱 Social Campaigns")
@router.message(F.text=="🎨 Design Services")
async def services(m:Message):
    await m.answer("Select a legitimate service:",reply_markup=services_keyboard())

@router.message(F.text.in_(list(SERVICE_COSTS.keys())))
async def pick_service(m:Message,s:FSMContext):
    name=m.text; cost=SERVICE_COSTS[name]
    await s.update_data(service=name,cost=cost); await s.set_state(Flow.order_details)
    await m.answer(f"Send a short brief for <b>{name}</b> (no passwords, OTPs or account access). Price: {cost} coins.")

@router.message(Flow.order_details)
async def order(m:Message,s:FSMContext,bot:Bot):
    d=await s.get_data(); uid=m.from_user.id
    row=await get("SELECT balance FROM users WHERE user_id=?",(uid,)); bal=row[0] if row else 0
    if bal<d["cost"]:
        await m.answer(f"Not enough coins. Required {d['cost']}; balance {bal}. Choose Buy Coins.")
        await s.clear(); return
    oid=await run("INSERT INTO orders(user_id,service,details,cost) VALUES(?,?,?,?)",(uid,d["service"],m.text[:1500],d["cost"]))
    await run("UPDATE users SET balance=balance-? WHERE user_id=?",(d["cost"],uid))
    await m.answer(f"✅ Order #{oid} submitted. {d['cost']} coins deducted. Admin will review it.")
    from aiogram.types import InlineKeyboardMarkup,InlineKeyboardButton
    kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Complete",callback_data=f"ord:done:{oid}"),InlineKeyboardButton(text="Reject + Refund",callback_data=f"ord:refund:{oid}")]])
    for a in ADMIN_IDS:
        try: await bot.send_message(a,f"New order #{oid}\nUser {uid}\n{d['service']} — {d['cost']} coins\nBrief: {m.text[:900]}",reply_markup=kb)
        except Exception: pass
    await s.clear()

@router.message(F.text=="👛 Wallet")
async def wallet(m:Message):
    r=await get("SELECT balance FROM users WHERE user_id=?",(m.from_user.id,))
    await m.answer(f"👛 Wallet balance: <b>{r[0] if r else 0} coins</b>")

@router.message(F.text=="💎 Buy Coins")
async def buy(m:Message,s:FSMContext):
    n=await setting("nagad_number","Admin has not configured the Nagad number yet")
    await m.answer(f"💳 Send payment to Nagad: <code>{n}</code>\nThen send payment amount in BDT.")
    await s.set_state(Flow.pay_amount)

@router.message(Flow.pay_amount)
async def amount(m:Message,s:FSMContext):
    try:
        a=float(m.text); rate=float(await setting("coins_per_bdt","1"))
        if a<=0 or a>100000: raise ValueError()
    except Exception:
        await m.answer("Send a valid amount."); return
    coins=int(a*rate)
    if coins<1: await m.answer("Amount is too small."); return
    await s.update_data(amount=a,coins=coins); await s.set_state(Flow.pay_trx)
    await m.answer(f"Expected {coins} coins after verification. Now send Nagad Transaction ID.")

@router.message(Flow.pay_trx)
async def trx(m:Message,s:FSMContext,bot:Bot):
    d=await s.get_data()
    pid=await run("INSERT INTO payments(user_id,amount,coins,trx) VALUES(?,?,?,?)",(m.from_user.id,d["amount"],d["coins"],m.text[:100]))
    await m.answer(f"Payment request #{pid} sent. Coins are credited only after admin verifies the transaction.")
    from aiogram.types import InlineKeyboardMarkup,InlineKeyboardButton
    kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Approve",callback_data=f"pay:yes:{pid}"),InlineKeyboardButton(text="Reject",callback_data=f"pay:no:{pid}")]])
    for a in ADMIN_IDS:
        try: await bot.send_message(a,f"Payment #{pid}\nUser {m.from_user.id}\n{d['amount']} BDT → {d['coins']} coins\nTRX: {m.text}",reply_markup=kb)
        except Exception: pass
    await s.clear()

@router.message(F.text=="📦 My Orders")
async def orders(m:Message):
    rows=await many("SELECT id,service,cost,status FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 10",(m.from_user.id,))
    await m.answer("📦 Your Orders\n"+("\n".join([f"#{r[0]} {r[1]} · {r[2]} coins · {r[3]}" for r in rows]) if rows else "No orders yet."))

@router.message(F.text=="👥 Referral")
async def referral(m:Message,bot:Bot):
    link=await create_start_link(bot,str(m.from_user.id))
    await m.answer(f"Your referral link:\n{link}\nBonus: {REFERRAL_BONUS} coins after your invited user's first approved coin purchase.")
