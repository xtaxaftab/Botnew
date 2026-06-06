import telebot
from telebot import types
import sqlite3
import random
import string
import datetime
import qrcode
import os
import sys

# New Token and Verified Admin ID
BOT_TOKEN = "8741178343:AAGdP1uZB-TTSAP988cJ7ZsbgJyohK0iR0w"
ADMIN_ID = 5883589730
merchant_upi = "YOUR_FAMPAY_UPI_ID@fam"  # 👈 Yahan apni asli Fampay UPI ID daal dena

bot = telebot.TeleBot(BOT_TOKEN)
user_states = {}

# ----------------- DATABASE MANAGEMENT SYSTEM -----------------
def init_db():
    conn = sqlite3.connect("store.db")
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            name TEXT,
            username TEXT,
            join_date TEXT,
            status TEXT DEFAULT 'Active'
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            name TEXT UNIQUE
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            duration TEXT,
            price INTEGER,
            FOREIGN KEY(product_id) REFERENCES products(id)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id INTEGER,
            license_key TEXT UNIQUE,
            file_link TEXT,
            tutorial_link TEXT,
            status TEXT DEFAULT 'UNUSED',
            used_by INTEGER DEFAULT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(id)
        )
    ''')
    conn.commit()
    conn.close()

try:
    init_db()
except Exception as e:
    print(f"Database Initialization Error: {e}", file=sys.stderr, flush=True)

# ----------------- REPLY KEYBOARDS -----------------
def get_main_keyboard(user_id):
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add(types.KeyboardButton("ESP AIMBOT"), types.KeyboardButton("PBC WALLHACK"))
    markup.add(types.KeyboardButton("Send Feedback"), types.KeyboardButton("Help & Support"))
    markup.add(types.KeyboardButton("My ID"), types.KeyboardButton("My Keys"))
    markup.add(types.KeyboardButton("How To Use Bot"))
    if user_id == ADMIN_ID:
        markup.add(types.KeyboardButton("Admin Panel"))
    return markup

def get_admin_inline():
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("➕ Add Product", callback_data="admin_add_product"),
        types.InlineKeyboardButton("📅 Add Plan", callback_data="admin_add_plan"),
        types.InlineKeyboardButton("🔑 Add Keys", callback_data="admin_add_keys"),
        types.InlineKeyboardButton("🔙 Back to Main", callback_data="admin_back_main")
    )
    return markup

# ----------------- SYSTEM COMMAND HANDLERS -----------------
@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    user_name = message.from_user.first_name or "‎ㅤ"
    username = f"@{message.from_user.username}" if message.from_user.username else "@None"
    current_date = datetime.datetime.now().strftime("%Y-%m-%d")

    try:
        conn = sqlite3.connect("store.db")
        cursor = conn.cursor()
        cursor.execute("SELECT join_date FROM users WHERE user_id = ?", (user_id,))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO users (user_id, name, username, join_date) VALUES (?, ?, ?, ?)", 
                           (user_id, user_name, username, current_date))
            conn.commit()
        conn.close()
    except Exception as e:
        print(f"Start Log Error: {e}", flush=True)

    user_states.pop(user_id, None)
    bot.send_message(
        message.chat.id, 
        f"🌟 Hello *{user_name}*! Welcome to KityShopBot. Choose an option from the menu below:", 
        reply_markup=get_main_keyboard(user_id),
        parse_mode="Markdown"
    )

# ----------------- ADMIN STATE CONTEXT INPUTS -----------------
@bot.message_handler(func=lambda message: message.from_user.id == ADMIN_ID and message.from_user.id in user_states)
def process_admin_inputs(message):
    user_id = message.from_user.id
    state = user_states[user_id]
    
    if state["action"] == "adding_product_name":
        category = state["category"]
        brand_name = message.text.strip()
        
        conn = sqlite3.connect("store.db")
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO products (category, name) VALUES (?, ?)", (category, brand_name))
            conn.commit()
            bot.send_message(message.chat.id, f"✅ *Product Added Successfully!*\n\n📁 Server: `{category}`\n📦 Brand Name: *{brand_name}*", parse_mode="Markdown")
        except sqlite3.IntegrityError:
            bot.send_message(message.chat.id, "❌ Error: This product name already exists.")
        finally:
            conn.close()
        user_states.pop(user_id, None)

    elif state["action"] == "adding_plan_details":
        prod_id = state["product_id"]
        try:
            duration, price = message.text.split(",")
            conn = sqlite3.connect("store.db")
            cursor = conn.cursor()
            cursor.execute("INSERT INTO plans (product_id, duration, price) VALUES (?, ?, ?)", (prod_id, duration.strip(), int(price.strip())))
            conn.commit()
            conn.close()
            bot.send_message(message.chat.id, f"✅ *Plan Created Successfully!*\n\nDuration: `{duration.strip()}`\nPrice: `求{price.strip()}`")
        except Exception:
            bot.send_message(message.chat.id, "❌ Invalid Format! Please use: `Duration,Price` format.")
        user_states.pop(user_id, None)

    elif state["action"] == "adding_key_data":
        plan_id = state["plan_id"]
        try:
            parts = message.text.split(",")
            lic_key, file_l, tuto_l = parts[0].strip(), parts[1].strip(), parts[2].strip()
            
            conn = sqlite3.connect("store.db")
            cursor = conn.cursor()
            cursor.execute("INSERT INTO keys (plan_id, license_key, file_link, tutorial_link) VALUES (?, ?, ?, ?)", (plan_id, lic_key, file_l, tuto_l))
            conn.commit()
            conn.close()
            bot.send_message(message.chat.id, "✅ Stock License Key inserted safely into database!")
        except Exception:
            bot.send_message(message.chat.id, "❌ Format error! Send details as: `LicenseKey,FileLink,VideoTutorialLink`")
        user_states.pop(user_id, None)

# ----------------- GENERAL REPLY BUTTON TEXT HANDLERS -----------------
@bot.message_handler(func=lambda message: True)
def handle_text_buttons(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    text = message.text

    if text == "Admin Panel":
        if user_id != ADMIN_ID:
            bot.send_message(chat_id, "❌ Unauthorized Access!")
            return
        bot.send_message(chat_id, "🔧 *Admin Panel*", reply_markup=get_admin_inline(), parse_mode="Markdown")

    elif text in ["ESP AIMBOT", "PBC WALLHACK"]:
        category = "Esp Aimbot Server" if text == "ESP AIMBOT" else "Wallhack Server"
        
        conn = sqlite3.connect("store.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM products WHERE category = ?", (category,))
        products = cursor.fetchall()
        conn.close()
        
        markup = types.InlineKeyboardMarkup(row_width=1)
        if products:
            for p in products:
                markup.add(types.InlineKeyboardButton(p[1], callback_data=f"view_product_{p[0]}"))
        markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="user_back_category"))
        bot.send_message(chat_id, f"🛒 *Select Product under {text}:*", reply_markup=markup, parse_mode="Markdown")

    elif text == "My ID":
        conn = sqlite3.connect("store.db")
        cursor = conn.cursor()
        cursor.execute("SELECT join_date, status, name, username FROM users WHERE user_id = ?", (user_id,))
        user_data = cursor.fetchone()
        conn.close()
        
        join_date, status, db_name, db_username = user_data if user_data else (datetime.datetime.now().strftime("%Y-%m-%d"), "Active", message.from_user.first_name, "@None")
        
        profile_text = (
            "🆔 *Your Telegram Details:*\n\n"
            f"👤 Name: {db_name}\n"
            f"🔢 ID: `{user_id}`\n"
            f"☎️ Username: {db_username}\n"
            f"🔥 Joined: {join_date}\n"
            f"🟢 Status: {status}"
        )
        bot.send_message(chat_id, profile_text, parse_mode="Markdown")

    elif text == "My Keys":
        conn = sqlite3.connect("store.db")
        cursor = conn.cursor()
        cursor.execute("SELECT license_key FROM keys WHERE used_by = ?", (user_id,))
        rows = cursor.fetchall()
        conn.close()
        if rows:
            keys_list = "\n".join([f"• `{r[0]}`" for r in rows])
            bot.send_message(chat_id, f"🔑 *Your Active Keys:*\n\n{keys_list}", parse_mode="Markdown")
        else:
            bot.send_message(chat_id, "🔑 *Your Active Keys:*\n\nNo active keys found assigned to your ID.", parse_mode="Markdown")

    elif text == "Send Feedback":
        bot.send_message(chat_id, "📝 Please send your suggestions or feedback directly to the owner.")

    elif text == "Help & Support":
        bot.send_message(chat_id, "ℹ️ *Support Panel:*\n\nIf you face any issues, contact support handler or join updates channel.", parse_mode="Markdown")

    elif text == "How To Use Bot":
        bot.send_message(chat_id, "📖 *How to use this bot:*\n\n1. Select your preferred game setup.\n2. Scan the dynamic QR.\n3. Verify to auto-receive logs.", parse_mode="Markdown")

# ----------------- SYSTEM INLINE CALLBACK PROCESSOR -----------------
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    
    if call.data.startswith("view_product_"):
        prod_id = call.data.split("_")[2]
        conn = sqlite3.connect("store.db")
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM products WHERE id = ?", (prod_id,))
        prod_name = cursor.fetchone()[0]
        cursor.execute("SELECT id, duration, price FROM plans WHERE product_id = ?", (prod_id,))
        plans = cursor.fetchall()
        conn.close()
        
        markup = types.InlineKeyboardMarkup(row_width=1)
        for p in plans:
            markup.add(types.InlineKeyboardButton(f"{p[1]} • ₹{p[2]}", callback_data=f"buy_plan_{p[0]}"))
        bot.edit_message_text(f"📦 *{prod_name}*\n\nSelect duration:", chat_id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")

    elif call.data.startswith("buy_plan_"):
        plan_id = call.data.split("_")[2]
        conn = sqlite3.connect("store.db")
        cursor = conn.cursor()
        cursor.execute('SELECT products.name, plans.duration, plans.price FROM plans JOIN products ON plans.product_id = products.id WHERE plans.id = ?', (plan_id,))
        prod_name, duration, price = cursor.fetchone()
        conn.close()
        
        order_id = f"FAMPAY{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(1000,9999)}"
        upi_url = f"upi://pay?pa={merchant_upi}&pn=KityShop&am={price}&cu=INR&tn={order_id}"
        
        qr_img = qrcode.make(upi_url)
        qr_filename = f"qr_{user_id}.png"
        qr_img.save(qr_filename)
        
        invoice_text = (
            f"💳 *Pay ₹{price} to get {prod_name} {duration} Licence*\n\n"
            f"Order ID: `{order_id}`\n"
            f"⏳ *Waiting for payment...*\n\n"
            f"_After successful payment, click verification button below._"
        )
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("✅ I Have Paid (Verify)", callback_data=f"pay_success_{plan_id}"))
        
        with open(qr_filename, 'rb') as photo:
            bot.send_photo(chat_id, photo, caption=invoice_text, reply_markup=markup, parse_mode="Markdown")
        os.remove(qr_filename)

    elif call.data.startswith("pay_success_"):
        plan_id = call.data.split("_")[2]
        conn = sqlite3.connect("store.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id, license_key, file_link, tutorial_link FROM keys WHERE plan_id = ? AND status = 'UNUSED' LIMIT 1", (plan_id,))
        key_data = cursor.fetchone()
        
        if key_data:
            key_db_id, license_key, file_link, tutorial_link = key_data
            cursor.execute("UPDATE keys SET status = 'USED', used_by = ? WHERE id = ?", (user_id, key_db_id))
            conn.commit()
            
            delivery_text = (
                "✅ *Payment Successfully Received!*\n\n"
                f"🔑 *License Key:* `{license_key}`\n\n"
                "⚠️ *Note:* Please copy your license key first, then open the game.\n\n"
                f"📁 *File Link:* {file_link}\n"
                f"🎥 *Setup Tutorial Video:* {tutorial_link}"
            )
            bot.send_message(chat_id, delivery_text, parse_mode="Markdown")
        else:
            bot.send_message(chat_id, "❌ *Stock Out!* No unused keys found inside database. Contact Admin.")
        conn.close()

    elif call.data == "admin_add_product":
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("🤖 Esp Aimbot Server", callback_data="set_cat_esp"), types.InlineKeyboardButton("🧱 Wallhack Server", callback_data="set_cat_wall"))
        bot.edit_message_text("Select Category:", chat_id, call.message.message_id, reply_markup=markup)
    elif call.data in ["set_cat_esp", "set_cat_wall"]:
        category = "Esp Aimbot Server" if call.data == "set_cat_esp" else "Wallhack Server"
        user_states[user_id] = {"action": "adding_product_name", "category": category}
        bot.send_message(chat_id, f"📝 Selected Server: {category}\nType Brand/Cheat Name:")
    elif call.data == "admin_add_plan":
        conn = sqlite3.connect("store.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM products")
        prods = cursor.fetchall()
        conn.close()
        markup = types.InlineKeyboardMarkup(row_width=1)
        for p in prods: markup.add(types.InlineKeyboardButton(p[1], callback_data=f"addplan_to_{p[0]}"))
        bot.edit_message_text("Select Product:", chat_id, call.message.message_id, reply_markup=markup)
    elif call.data.startswith("addplan_to_"):
        user_states[user_id] = {"action": "adding_plan_details", "product_id": call.data.split("_")[2]}
        bot.send_message(chat_id, "Format: `Duration,Price` (e.g. `1 Days,150`)")
    elif call.data == "admin_add_keys":
        conn = sqlite3.connect("store.db")
        cursor = conn.cursor()
        cursor.execute('SELECT plans.id, products.name, plans.duration FROM plans JOIN products ON plans.product_id = products.id')
        plans_list = cursor.fetchall()
        conn.close()
        markup = types.InlineKeyboardMarkup(row_width=1)
        for p in plans_list: markup.add(types.InlineKeyboardButton(f"{p[1]} ({p[2]})", callback_data=f"addkey_to_{p[0]}"))
        bot.edit_message_text("Select Plan:", chat_id, call.message.message_id, reply_markup=markup)
    elif call.data.startswith("addkey_to_"):
        user_states[user_id] = {"action": "adding_key_data", "plan_id": call.data.split("_")[2]}
        bot.send_message(chat_id, "Format: `LicenseKey,FileLink,VideoTutorialLink`")
    elif call.data == "admin_back_main":
        user_states.pop(user_id, None)
        bot.delete_message(chat_id, call.message.message_id)

# ----------------- RUNTIME POLLING INITIALIZATION -----------------
if __name__ == "__main__":
    print("KityShopBot process initiated safely...", flush=True)
    bot.infinity_polling(timeout=20, long_polling_timeout=10)
