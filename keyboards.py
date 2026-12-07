from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
def user_keyboard(admin=False):
    rows = [
      [KeyboardButton(text="📱 Social Campaigns"), KeyboardButton(text="🎨 Design Services")],
      [KeyboardButton(text="💎 Buy Coins"), KeyboardButton(text="👛 Wallet")],
      [KeyboardButton(text="📦 My Orders"), KeyboardButton(text="👥 Referral")]
    ]
    if admin: rows.append([KeyboardButton(text="⚙️ Admin Panel")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, input_field_placeholder="Choose an option")
def admin_keyboard():
    return ReplyKeyboardMarkup(keyboard=[
      [KeyboardButton(text="💳 Set Nagad Number"), KeyboardButton(text="💱 Set Coin Rate")],
      [KeyboardButton(text="🧾 Pending Payments"), KeyboardButton(text="📦 Pending Orders")],
      [KeyboardButton(text="📢 Broadcast"), KeyboardButton(text="📊 Statistics")],
      [KeyboardButton(text="🏠 Main Menu")]
    ], resize_keyboard=True)
def services_keyboard():
    return ReplyKeyboardMarkup(keyboard=[
      [KeyboardButton(text="Content Strategy"), KeyboardButton(text="Campaign Planning")],
      [KeyboardButton(text="Profile Design"), KeyboardButton(text="Logo Design")],
      [KeyboardButton(text="Thumbnail Design"), KeyboardButton(text="Video Editing")],
      [KeyboardButton(text="⬅️ Main Menu")]
    ], resize_keyboard=True)
