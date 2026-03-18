"""
Bot Kiểm Tra Phạt Nguội Toàn Quốc 🇻🇳
@phatnguoitoanquoc_bot clone
"""

import logging
import sqlite3
import requests
from datetime import datetime, time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, filters, ContextTypes
)

# ============ CONFIG ============
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"  # Lấy từ @BotFather
API_BASE = "http://localhost:3000" # Node.js API server (phạt nguội)
# ================================

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ============ DATABASE ============
def init_db():
    conn = sqlite3.connect('phatnguoi.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            plate_number TEXT,
            vehicle_type TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS violations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_number TEXT,
            violation_type TEXT,
            location TEXT,
            violation_date TEXT,
            fine_amount TEXT,
            status TEXT,
            checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def add_user(user_id, username):
    conn = sqlite3.connect('phatnguoi.db')
    c = conn.cursor()
    c.execute('INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)',
              (user_id, username))
    conn.commit()
    conn.close()

def add_vehicle(user_id, plate_number, vehicle_type='oto'):
    conn = sqlite3.connect('phatnguoi.db')
    c = conn.cursor()
    c.execute('INSERT INTO vehicles (user_id, plate_number, vehicle_type) VALUES (?, ?, ?)',
              (user_id, plate_number, vehicle_type))
    conn.commit()
    conn.close()

def get_user_vehicles(user_id):
    conn = sqlite3.connect('phatnguoi.db')
    c = conn.cursor()
    c.execute('SELECT id, plate_number, vehicle_type FROM vehicles WHERE user_id = ?', (user_id,))
    result = c.fetchall()
    conn.close()
    return result

def remove_vehicle(vehicle_id, user_id):
    conn = sqlite3.connect('phatnguoi.db')
    c = conn.cursor()
    c.execute('DELETE FROM vehicles WHERE id = ? AND user_id = ?', (vehicle_id, user_id))
    conn.commit()
    conn.close()

# ============ PHẠT NGUỘI API ============
def check_violation(plate_number, vehicle_type='oto'):
    """
    Tra cứu phạt nguội qua Node.js API server
    API server lấy data từ csgt.vn (có auto captcha)
    """
    try:
        # Map vehicle type
        vehicle_map = {
            "oto": "1",
            "xemay": "2",
            "xedien": "2"
        }
        xe = vehicle_map.get(vehicle_type, "1")

        response = requests.get(
            f"{API_BASE}/api",
            params={"licensePlate": plate_number, "vehicleType": vehicle_type},
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()

            if data.get("success") and data.get("violations"):
                violations = []
                for v in data["violations"]:
                    violations.append({
                        "type": v.get("violationBehavior", "Không rõ"),
                        "location": v.get("violationLocation", "Không rõ"),
                        "date": v.get("violationTime", "Không rõ"),
                        "fine": v.get("fineAmount", "Xem tại CSGT"),
                        "status": v.get("status", "Không rõ")
                    })
                return {"status": "success", "plate": plate_number, "violations": violations}
            else:
                return {"status": "success", "plate": plate_number, "violations": []}
        else:
            return {"status": "error", "message": f"API returned {response.status_code}"}

    except requests.exceptions.Timeout:
        return {"status": "error", "message": "API timeout (captcha có thể đang retry)"}
    except Exception as e:
        logger.error(f"API error: {e}")
        return {"status": "error", "message": str(e)}

# ============ HANDLERS ============
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    add_user(user.id, user.username or user.first_name)

    welcome = f"""
🚗 **Kiểm Tra Phạt Nguội Toàn Quốc** 🇻🇳

Xin chào {user.first_name}! 👋

⚡ **Ưu điểm:**
🔸 Hỗ trợ Ô tô, xe máy, xe đạp điện
🔸 Hoàn toàn miễn phí!
🔸 Thông báo vi phạm hằng ngày

📋 **Lệnh:**
/plate - Đăng ký biển số xe
/list - Xem xe đã đăng ký
/check - Kiểm tra phạt ngay
/remove - Xóa xe
/help - Hướng dẫn

🔑 Nhập biển số xe để bắt đầu!
    """
    await update.message.reply_text(welcome, parse_mode='Markdown')

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
📋 **Hướng dẫn sử dụng:**

**1️⃣ Đăng ký xe:**
Nhập: `51A-12345` (biển số)

**2️⃣ Kiểm tra phạt:**
Dùng /check hoặc nhập biển số trực tiếp

**3️⃣ Loại xe:**
- Ô tô: `51A-12345`
- Xe máy: `59X1-12345`
- Xe điện: `59LD-12345`

**4️⃣ Thông báo tự động:**
Bot sẽ gửi thông báo mỗi ngày nếu có vi phạm mới.

📞 Liên hệ admin nếu cần hỗ trợ.
    """
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def plate_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [
            InlineKeyboardButton("🚗 Ô tô", callback_data="type_oto"),
            InlineKeyboardButton("🏍️ Xe máy", callback_data="type_xemay"),
            InlineKeyboardButton("🚲 Xe điện", callback_data="type_xedien"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Chọn loại xe và nhập biển số:",
        reply_markup=reply_markup
    )

async def list_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    vehicles = get_user_vehicles(user_id)

    if not vehicles:
        await update.message.reply_text(
            "📭 Chưa có xe nào.\nDùng /plate để đăng ký!"
        )
        return

    text = "🚗 **Xe đã đăng ký:**\n\n"
    for v_id, plate, vtype in vehicles:
        type_emoji = {"oto": "🚗", "xemay": "🏍️", "xedien": "🚲"}.get(vtype, "🚗")
        text += f"{type_emoji} `{plate}` ({vtype})\n"

    text += f"\n📊 Tổng: {len(vehicles)} xe"
    await update.message.reply_text(text, parse_mode='Markdown')

async def check_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    vehicles = get_user_vehicles(user_id)

    if not vehicles:
        await update.message.reply_text("📭 Chưa có xe. Dùng /plate để đăng ký!")
        return

    await update.message.reply_text("⏳ Đang kiểm tra...")

    for v_id, plate, vtype in vehicles:
        result = check_violation(plate, vtype)

        if result["status"] == "success":
            if result.get("violations"):
                text = f"⚠️ **{plate}** có vi phạm!\n\n"
                for v in result["violations"]:
                    text += f"🔴 {v['type']}\n"
                    text += f"📍 {v['location']}\n"
                    text += f"📅 {v['date']}\n"
                    text += f"💰 {v['fine']}\n"
                    text += f"📋 {v['status']}\n\n"
            else:
                text = f"✅ **{plate}** — Không có vi phạm!\n"
        else:
            text = f"❌ Lỗi kiểm tra **{plate}**\n"

        await update.message.reply_text(text, parse_mode='Markdown')

async def remove_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    vehicles = get_user_vehicles(user_id)

    if not vehicles:
        await update.message.reply_text("📭 Không có xe để xóa.")
        return

    keyboard = []
    for v_id, plate, vtype in vehicles:
        keyboard.append([
            InlineKeyboardButton(
                f"❌ Xóa {plate}",
                callback_data=f"remove_{v_id}"
            )
        ])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Chọn xe để xóa:", reply_markup=reply_markup)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip().upper()

    # Kiểm tra format biển số
    if any(c.isdigit() for c in text) and len(text) >= 5:
        # Auto detect vehicle type
        if "X1" in text or "X2" in text or "X3" in text:
            vtype = "xemay"
        elif "LD" in text:
            vtype = "xedien"
        else:
            vtype = "oto"

        user_id = update.effective_user.id
        add_vehicle(user_id, text, vtype)

        await update.message.reply_text(
            f"✅ Đã đăng ký `{text}` ({vtype})\n"
            f"⏳ Đang kiểm tra phạt nguội...",
            parse_mode='Markdown'
        )

        result = check_violation(text, vtype)

        if result["status"] == "success":
            if result.get("violations"):
                response = f"⚠️ **{text}** có vi phạm!\n\n"
                for v in result["violations"]:
                    response += f"🔴 {v['type']}\n📍 {v['location']}\n📅 {v['date']}\n💰 {v['fine']}\n\n"
            else:
                response = f"✅ **{text}** — Không có vi phạm!"
        else:
            response = f"❌ Lỗi kiểm tra. Thử lại sau!"

        await update.message.reply_text(response, parse_mode='Markdown')
    else:
        await update.message.reply_text(
            "❓ Nhập biển số xe để kiểm tra.\nVí dụ: `51A-12345`",
            parse_mode='Markdown'
        )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("type_"):
        vtype = data.replace("type_", "")
        context.user_data["vehicle_type"] = vtype
        type_name = {"oto": "Ô tô", "xemay": "Xe máy", "xedien": "Xe điện"}.get(vtype, "Ô tô")
        await query.edit_message_text(
            f"✅ Loại: {type_name}\n\n🔑 Nhập biển số xe:"
        )

    elif data.startswith("remove_"):
        vehicle_id = int(data.replace("remove_", ""))
        user_id = query.from_user.id
        remove_vehicle(vehicle_id, user_id)
        await query.edit_message_text("✅ Đã xóa xe!")

async def daily_check(context: ContextTypes.DEFAULT_TYPE):
    """Job chạy hàng ngày để check phạt nguội"""
    conn = sqlite3.connect('phatnguoi.db')
    c = conn.cursor()
    c.execute('SELECT DISTINCT user_id FROM vehicles')
    users = c.fetchall()

    for (user_id,) in users:
        c.execute('SELECT plate_number, vehicle_type FROM vehicles WHERE user_id = ?', (user_id,))
        vehicles = c.fetchall()

        for plate, vtype in vehicles:
            result = check_violation(plate, vtype)
            if result["status"] == "success" and result.get("violations"):
                text = f"🔔 **Thông báo phạt nguội**\n\n⚠️ **{plate}** có vi phạm mới!\n\n"
                for v in result["violations"]:
                    text += f"🔴 {v['type']}\n📍 {v['location']}\n💰 {v['fine']}\n\n"

                await context.bot.send_message(
                    chat_id=user_id,
                    text=text,
                    parse_mode='Markdown'
                )

    conn.close()

# ============ MAIN ============
def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("plate", plate_cmd))
    app.add_handler(CommandHandler("list", list_cmd))
    app.add_handler(CommandHandler("check", check_cmd))
    app.add_handler(CommandHandler("remove", remove_cmd))

    # Buttons
    app.add_handler(CallbackQueryHandler(button_handler))

    # Text messages (biển số)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Schedule daily check (8:00 AM)
    app.job_queue.run_daily(
        daily_check,
        time=time(hour=8, minute=0),
        name="daily_violation_check"
    )

    print("🚗 Bot Phạt Nguội đang chạy...")
    app.run_polling()

if __name__ == "__main__":
    main()
