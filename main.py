import os
import asyncio
import logging
import json
import re
import time
from datetime import timedelta
from threading import Thread

# ==========================================
# 🛑 CRITICAL RENDER FIX: EVENT LOOP SETUP
# Pyrogram import hone se PEHLE hona zaroori hai
# ==========================================
try:
    loop = asyncio.get_running_loop()
except RuntimeError:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

from pyrogram import Client, filters
from flask import Flask
from dotenv import load_dotenv

# Load Environment Variables
load_dotenv()

# ==========================================
# ⚙️ SYSTEM CONFIGURATIONS
# ==========================================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FrexxxyOSINT")

API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
SESSION_STRING = os.getenv("SESSION_STRING", "")

TARGET_BOT = os.getenv("TARGET_BOT", "@Randominsight_bot")
SYSTEM_NAME = os.getenv("SYSTEM_NAME", "@frexxxy")

OWNER_ID = int(os.getenv("OWNER_ID", "0"))
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
AUTHORIZED_USERS = [OWNER_ID, ADMIN_ID]
START_TIME = time.time()

# ==========================================
# 🌐 FLASK WEB SERVER (For Render 24/7 Uptime)
# ==========================================
web_app = Flask(__name__)

@web_app.route('/')
def home():
    return f"🤖 {SYSTEM_NAME} VIP Engine is Running Seamlessly on Render!"

def run_server():
    asyncio.set_event_loop(asyncio.new_event_loop())
    port = int(os.environ.get("PORT", 8080))
    web_app.run(host="0.0.0.0", port=port)

# ==========================================
# 🤖 PYROGRAM SESSION INITIALIZATION
# ==========================================
app = Client(
    "vip_session_engine",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=SESSION_STRING
)

# ==========================================
# 🎨 VIP MENU GENERATOR
# ==========================================
def get_vip_menu(user):
    return (
        f"✦ ━━━━━━━━━━━━━━━━━━━━ ✦\n"
        f"👑 **𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏 𝐏𝐀𝐍𝐄𝐋** 👑\n"
        f"✦ ━━━━━━━━━━━━━━━━━━━━ ✦\n"
        f"👤 **𝐔𝐬𝐞𝐫:** `{user.first_name}` | 🆔 `{user.id}`\n\n"
        f"🌐 **𝗜𝐍𝐅𝐎 𝐂𝐎𝐌𝐌𝐀𝐍𝐃𝐒**\n"
        f"• 📱 `/num` ➾ Phone Details\n"
        f"• 💳 `/aadhar` ➾ Aadhaar Details\n"
        f"• 👨‍👩‍👧 `/familyinfo` ➾ Family Details\n"
        f"• 🚙 `/vnum` ➾ Vehicle to Mobile\n"
        f"• 🇵🇰 `/paknum` ➾ Pak Database\n"
        f"• 📱 `/mpnum` ➾ MP State Num Details\n\n"
        f"🏦 **𝐅𝐈𝐍𝐀𝐍𝐂𝐄 & 𝐆𝐎𝐕𝐓**\n"
        f"• 💳 `/advpan` ➾ Advance PAN\n"
        f"• 🏦 `/ifsc` ➾ Bank IFSC\n"
        f"• 📄 `/gst` ➾ Business Data\n"
        f"• 📍 `/pincode` ➾ Area Pincode\n"
        f"• 🗳️ `/voter` ➾ Voter ID Details\n"
        f"• 📋 `/ration` ➾ Ration Card\n\n"
        f"🛢️ **𝐔𝐓𝐈𝐋𝐈𝐓𝐈𝐄𝐒 & 𝐒𝐎𝐂𝐈𝐀𝐋**\n"
        f"• 📞 `/tgnum` ➾ Telegram User Info\n"
        f"• 🛢️ `/lpg` ➾ LPG Consumer\n"
        f"• 🛢️ `/bharatgas` ➾ Bharat Gas\n"
        f"• ⛽ `/hpgas` ➾ HP Gas\n"
        f"• 👤 `/myid` ➾ Check your User ID\n\n"
        f"⚡ 𝐏𝐨𝐰𝐞𝐫𝐞𝐝 𝐁𝐲 : {SYSTEM_NAME}\n"
        f"✦ ━━━━━━━━━━━━━━━━━━━━ ✦"
    )

# ==========================================
# ⏳ HACKER LOADING ANIMATION
# ==========================================
async def run_loading_animation(message):
    anim_msg = await message.reply_text("```ini\n▒▒▒▒▒▒▒▒▒▒ 0% [CONNECTING]\n```")
    bars = [
        "```ini\n███▒▒▒▒▒▒▒ 25% [CHECKING DB]\n```",
        "```ini\n██████▒▒▒▒ 50% [GETTING INFO]\n```",
        "```ini\n█████████▒ 80% [PROCESSING]\n```",
        "```ini\n██████████ 100% [COMPLETED]\n```"
    ]
    for bar in bars:
        await asyncio.sleep(0.6)
        try:
            await anim_msg.edit_text(bar)
        except Exception:
            pass
    return anim_msg

# ==========================================
# 🧹 SILENT BACKGROUND AUTO-DELETE ROUTINE
# ==========================================
async def auto_delete_task(cmd_msg, bot_msgs):
    # Phase 1: 30 seconds baad bot ka response/menu delete
    await asyncio.sleep(30)
    for m in bot_msgs:
        try:
            await m.delete()
        except Exception:
            pass

    # Phase 2: Agle 30 seconds (Total 60s) baad user ki command delete
    await asyncio.sleep(30)
    try:
        await cmd_msg.delete()
    except Exception:
        pass

# ==========================================
# 🎮 BASIC COMMAND HANDLERS
# ==========================================
@app.on_message(filters.command("ping", prefixes=["/", ".", "!"]))
async def cmd_ping(client, message):
    if not message.from_user or message.from_user.id not in AUTHORIZED_USERS:
        return
    uptime = str(timedelta(seconds=int(time.time() - START_TIME)))
    msg = await message.reply_text(
        f"⚡ **SYSTEM STATUS**\n━━━━━━━━━━━━\n"
        f"🕒 Uptime: `{uptime}`\n"
        f"✅ Status: `Online & Active`\n"
        f"🛡️ Protection: `Enabled`"
    )
    asyncio.create_task(auto_delete_task(message, [msg]))

@app.on_message(filters.command("myid", prefixes=["/", ".", "!"]))
async def cmd_myid(client, message):
    if not message.from_user:
        return
    msg = await message.reply_text(
        f"👤 **Aapki Telegram ID:** `{message.from_user.id}`\n\n⚡ 𝐏𝐨𝐰𝐞𝐫𝐞𝐝 𝐁𝐲 : {SYSTEM_NAME}"
    )
    asyncio.create_task(auto_delete_task(message, [msg]))

@app.on_message(filters.command("auth", prefixes=["/", ".", "!"]) & filters.private)
async def cmd_auth(client, message):
    if not message.from_user or message.from_user.id not in [OWNER_ID, ADMIN_ID]:
        return await message.reply_text("🚫 **Access Denied.**")
    if len(message.command) < 2:
        return await message.reply_text("❌ **Format:** `/auth [User_ID]`")
    try:
        user_id = int(message.command[1])
        if user_id not in AUTHORIZED_USERS:
            AUTHORIZED_USERS.append(user_id)
            await message.reply_text(f"✅ User `{user_id}` ko VIP Database access mil gaya hai.")
        else:
            await message.reply_text("ℹ️ User pehle se VIP list me hai.")
    except ValueError:
        await message.reply_text("❌ **Invalid ID!**")

@app.on_message(filters.command(["start", "help", "menu"], prefixes=["/", ".", "!"]))
async def cmd_start(client, message):
    if not message.from_user:
        return
    if message.chat.type.name == "PRIVATE" and message.from_user.id not in AUTHORIZED_USERS:
        msg = await message.reply_text(
            f"🛑 **ACCESS DENIED** 🛑\n\nIs Premium panel ko use karne ke liye Owner se permission lijiye.\n\n⚡ 𝐏𝐨𝐰𝐞𝐫𝐞𝐝 𝐁𝐲 : {SYSTEM_NAME}"
        )
        return asyncio.create_task(auto_delete_task(message, [msg]))

    vip_menu = get_vip_menu(message.from_user)
    msg = await message.reply_text(vip_menu, disable_web_page_preview=True)
    asyncio.create_task(auto_delete_task(message, [msg]))

# ==========================================
# 🚀 CORE OSINT ENGINE (TARGET BOT RELAY)
# ==========================================
@app.on_message(filters.command([
    "num", "aadhar", "familyinfo", "vnum", "paknum", "pincode",
    "advpan", "tgnum", "ifsc", "gst", "lpg", "bharatgas",
    "voter", "ration", "mpnum", "hpgas"
], prefixes=["/", ".", "!"]))
async def process_lookup(client, message):
    if not message.from_user:
        return
    if message.chat.type.name == "PRIVATE" and message.from_user.id not in AUTHORIZED_USERS:
        msg = await message.reply_text(
            f"🛑 **ACCESS DENIED** 🛑\n\nAapke paas is command ka access nahi hai.\n⚡ 𝐏𝐨𝐰𝐞𝐫𝐞𝐝 𝐁𝐲 : {SYSTEM_NAME}"
        )
        return asyncio.create_task(auto_delete_task(message, [msg]))

    if len(message.command) < 2:
        msg = await message.reply_text(f"❌ **Data missing!**\nSahi format: `/{message.command[0]} [value]`")
        return asyncio.create_task(auto_delete_task(message, [msg]))

    try:
        try:
            sent_req = await client.send_message(TARGET_BOT, message.text)
        except Exception as e:
            msg = await message.reply_text(
                f"❌ **Database Connection Error:** Ensure you have started {TARGET_BOT}.\nError: {e}"
            )
            return asyncio.create_task(auto_delete_task(message, [msg]))

        anim_msg = await run_loading_animation(message)

        # Queue / loading messages ignore karke asli JSON ya File fetch karna
        target_response = None
        ignore_words = [
            "wait", "searching", "processing", "loading",
            "fetching", "scanning", "queued", "queue",
            "search #", "in progress", "please wait"
        ]

        for _ in range(30):
            await asyncio.sleep(2)
            async for log in client.get_chat_history(TARGET_BOT, limit=6):
                if log.id <= sent_req.id:
                    break
                if log.outgoing:
                    continue

                # File/Document aaye toh turant accept karo
                if log.document:
                    target_response = log
                    break

                text_content = (log.text or log.caption or "").lower().strip()
                if not text_content:
                    continue

                # Short status/queue messages ko skip karo
                if len(text_content) < 200 and any(word in text_content for word in ignore_words):
                    continue

                target_response = log
                break

            if target_response:
                break

        if not target_response:
            await anim_msg.edit_text("❌ **Timeout:** Database server is taking too long. Please try again.")
            return asyncio.create_task(auto_delete_task(message, [anim_msg]))

        raw_text = ""

        if target_response.document:
            await anim_msg.edit_text("```ini\n📂 [DOWNLOADING SECURE FILE]\n```")
            path = await client.download_media(target_response)
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                raw_text = f.read()
            if os.path.exists(path):
                os.remove(path)
        else:
            raw_text = target_response.text or target_response.caption or ""

        if not raw_text or len(raw_text.strip()) < 2:
            await anim_msg.edit_text("❌ **No Records Found in Database.**")
            return asyncio.create_task(auto_delete_task(message, [anim_msg]))

        clean_output = re.sub(r"⚡ Designed.*|@\w+|powered by.*", "", raw_text, flags=re.IGNORECASE).strip()

        command_used = message.command[0].upper()
        if "{" in clean_output or ":" in clean_output:
            final_msg = f"**🗂️ {command_used} INTELLIGENCE REPORT**\n```json\n{clean_output}\n```\n\n⚡ 𝐏𝐨𝐰𝐞𝐫𝐞𝐝 𝐁𝐲 : {SYSTEM_NAME}"
        else:
            final_msg = f"**🗂️ {command_used} INTELLIGENCE REPORT**\n`{clean_output}`\n\n⚡ 𝐏𝐨𝐰𝐞𝐫𝐞𝐝 𝐁𝐲 : {SYSTEM_NAME}"

        await anim_msg.delete()

        sent_messages = []
        if len(final_msg) > 4000:
            for i in range(0, len(final_msg), 4000):
                msg = await message.reply_text(final_msg[i:i+4000])
                sent_messages.append(msg)
                await asyncio.sleep(1)
        else:
            msg = await message.reply_text(final_msg)
            sent_messages.append(msg)

        # Silent auto-delete: 30s result, 60s user command
        asyncio.create_task(auto_delete_task(message, sent_messages))

    except Exception:
        try:
            msg = await message.reply_text("❌ **System Error:** Connection disrupted.")
            asyncio.create_task(auto_delete_task(message, [msg]))
        except Exception:
            pass

# ==========================================
# 🔥 MAIN EXECUTION PROCESS
# ==========================================
if __name__ == "__main__":
    Thread(target=run_server, daemon=True).start()
    print("⏳ Initializing VIP Session Engine...")
    print(f"✅ Bridge Connected to {TARGET_BOT}")
    app.run()
