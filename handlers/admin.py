from aiogram import Router,F,Bot
from aiogram.types import Message,CallbackQuery
from aiogram.fsm.state import StatesGroup,State
from aiogram.fsm.context import FSMContext
from config import ADMIN_IDS,REFERRAL_BONUS
from database import run,get,many,set_setting
from keyboards import admin_keyboard,user_keyboard
router=Router()
def admin(uid): return uid in ADMIN_IDS
class AFlow(StatesGroup):
    nagad=State(); rate=State(); broadcast=State()

@router.message(F.text=="⚙️ Admin Panel")
async def panel(m:Message):
    if not admin(m.from_user.id): return
    n=await get("SELECT value FROM settings WHERE key='nagad_number'")
    r=await get("SELECT value FROM settings WHERE key='coins_per_bdt'")
    await m.answer(f"⚙️ Admin Panel\nNagad: {n[0] if n else 'Not set'}\nCoin rate: {r[0] if r else '1'} coin/BDT",reply_markup=admin_keyboard())

@router.message(F.text=="💳 Set Nagad Number")
async def ask_nagad(m:Message,s:FSMContext):
    if not admin(m.from_user.id): return
    await s.set_state(AFlow.nagad); await m.answer("Send the new Nagad number.")
@router.message(AFlow.nagad)
async def save_nagad(m:Message,s:FSMContext):
    if not admin(m.from_user.id): return
    num="".join(c for c in m.text if c.isdigit())
    if not 10<=len(num)<=15: await m.answer("Invalid number. Try again."); return
    await set_setting("nagad_number",num); await m.answer(f"Nagad number updated: <code>{num}</code>"); await s.clear()

@router.message(F.text=="💱 Set Coin Rate")
async def ask_rate(m:Message,s:FSMContext):
    if not admin(m.from_user.id): return
    await s.set_state(AFlow.rate); await m.answer("Send coins per 1 BDT (example: 2).")
@router.message(AFlow.rate)
async def save_rate(m:Message,s:FSMContext):
    if not admin(m.from_user.id): return
    try:
        v=float(m.text)
        if not 0.01<=v<=1000: raise ValueError()
    except Exception: await m.answer("Enter a number between 0.01 and 1000."); return
    await set_setting("coins_per_bdt",v); await m.answer(f"Coin rate updated: {v} coins / BDT"); await s.clear()

@router.message(F.text=="🧾 Pending Payments")
async def payments(m:Message):
    if not admin(m.from_user.id): return
    rows=await many("SELECT id,user_id,amount,coins,trx FROM payments WHERE status='pending' ORDER BY id DESC LIMIT 20")
    if not rows: await m.answer("No pending payments."); return
    from aiogram.types import InlineKeyboardMarkup,InlineKeyboardButton
    for x in rows:
        kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Approve",callback_data=f"pay:yes:{x[0]}"),InlineKeyboardButton(text="Reject",callback_data=f"pay:no:{x[0]}")]])
        await m.answer(f"Payment #{x[0]} · User {x[1]} · {x[2]} BDT · {x[3]} coins · TRX {x[4]}",reply_markup=kb)

@router.callback_query(F.data.startswith("pay:"))
async def payment_action(c:CallbackQuery,bot:Bot):
    if not admin(c.from_user.id): await c.answer("Unauthorized",show_alert=True); return
    _,act,pid=c.data.split(":"); row=await get("SELECT user_id,coins,status FROM payments WHERE id=?",(int(pid),))
    if not row or row[2]!="pending": await c.answer("Already processed"); return
    uid,coins,_=row
    if act=="yes":
        await run("UPDATE payments SET status='approved' WHERE id=?",(int(pid),))
        await run("UPDATE users SET balance=balance+? WHERE user_id=?",(coins,uid))
        ref=await get("SELECT referred_by,referral_paid FROM users WHERE user_id=?",(uid,))
        if ref and ref[0] and not ref[1]:
            await run("UPDATE users SET balance=balance+? WHERE user_id=?",(REFERRAL_BONUS,ref[0]))
            await run("UPDATE users SET referral_paid=1 WHERE user_id=?",(uid,))
            try: await bot.send_message(ref[0],f"Referral reward: {REFERRAL_BONUS} coins added.")
            except Exception: pass
        await bot.send_message(uid,f"Payment approved. {coins} coins added.")
    else:
        await run("UPDATE payments SET status='rejected' WHERE id=?",(int(pid),)); await bot.send_message(uid,"Payment rejected. Contact admin if needed.")
    await c.message.edit_text(f"Payment #{pid} processed."); await c.answer()

@router.message(F.text=="📦 Pending Orders")
async def pending_orders(m:Message):
    if not admin(m.from_user.id): return
    rows=await many("SELECT id,user_id,service,details,cost FROM orders WHERE status='pending' ORDER BY id DESC LIMIT 20")
    if not rows: await m.answer("No pending orders."); return
    from aiogram.types import InlineKeyboardMarkup,InlineKeyboardButton
    for x in rows:
        kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Complete",callback_data=f"ord:done:{x[0]}"),InlineKeyboardButton(text="Reject + Refund",callback_data=f"ord:refund:{x[0]}")]])
        await m.answer(f"Order #{x[0]} · User {x[1]}\n{x[2]} · {x[4]} coins\n{x[3]}",reply_markup=kb)

@router.callback_query(F.data.startswith("ord:"))
async def order_action(c:CallbackQuery,bot:Bot):
    if not admin(c.from_user.id): await c.answer("Unauthorized",show_alert=True); return
    _,act,oid=c.data.split(":"); row=await get("SELECT user_id,cost,status FROM orders WHERE id=?",(int(oid),))
    if not row or row[2]!="pending": await c.answer("Already processed"); return
    uid,cost,_=row
    if act=="refund":
        await run("UPDATE orders SET status='rejected' WHERE id=?",(int(oid),))
        await run("UPDATE users SET balance=balance+? WHERE user_id=?",(cost,uid))
        await bot.send_message(uid,f"Order #{oid} rejected; {cost} coins refunded.")
    else:
        await run("UPDATE orders SET status='completed' WHERE id=?",(int(oid),)); await bot.send_message(uid,f"Order #{oid} completed.")
    await c.message.edit_text(f"Order #{oid} updated."); await c.answer()

@router.message(F.text=="📢 Broadcast")
async def ask_broadcast(m:Message,s:FSMContext):
    if not admin(m.from_user.id): return
    await s.set_state(AFlow.broadcast); await m.answer("Send the broadcast text.")
@router.message(AFlow.broadcast)
async def do_broadcast(m:Message,s:FSMContext,bot:Bot):
    if not admin(m.from_user.id): return
    users=await many("SELECT user_id FROM users"); sent=0
    for (uid,) in users:
        try: await bot.send_message(uid,m.text[:4000]); sent+=1
        except Exception: pass
    await m.answer(f"Broadcast sent to {sent}/{len(users)} users."); await s.clear()

@router.message(F.text=="📊 Statistics")
async def stats(m:Message):
    if not admin(m.from_user.id): return
    u=await get("SELECT COUNT(*) FROM users"); o=await get("SELECT COUNT(*) FROM orders"); p=await get("SELECT COUNT(*) FROM payments")
    await m.answer(f"Users: {u[0]}\nOrders: {o[0]}\nPayments: {p[0]}")
