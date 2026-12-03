import os
import asyncio
import logging
import json
import re
import time
import html as html_lib
from html.parser import HTMLParser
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
# 🧩 BUILT-IN HTML TO CLEAN JSON PARSER
# ==========================================
class SmartHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip_tags = {"script", "style", "head", "title", "noscript", "svg"}
        self.block_tags = {"div", "p", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "hr"}
        self.cell_tags = {"td", "th", "dt", "dd", "span", "label"}
        self.skip_depth = 0
        self.in_pre = False
        self.pre_blocks = []
        self.current_pre = []
        self.lines = []
        self.current_line = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self.skip_tags:
            self.skip_depth += 1
        elif tag in ("pre", "code"):
            self.in_pre = True
            self.current_pre = []
        elif self.skip_depth == 0 and tag in self.block_tags:
            self._flush_line()

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self.skip_tags and self.skip_depth > 0:
            self.skip_depth -= 1
        elif tag in ("pre", "code") and self.in_pre:
            self.in_pre = False
            block = "".join(self.current_pre).strip()
            if block:
                self.pre_blocks.append(block)
        elif self.skip_depth == 0:
            if tag in self.block_tags:
                self._flush_line()
            elif tag in self.cell_tags:
                self.current_line.append("\t")

    def handle_data(self, data):
        if self.in_pre:
            self.current_pre.append(data)
        if self.skip_depth == 0:
            cleaned = data.replace("\r", "").replace("\n", " ")
            if cleaned.strip():
                self.current_line.append(cleaned.strip() + " ")

    def _flush_line(self):
        text = "".join(self.current_line).strip()
        if text:
            self.lines.append(text)
        self.current_line = []

    def finalize(self):
        self._flush_line()


def clean_spam_value(val):
    if isinstance(val, dict):
        blocked_keys = {"developer", "powered_by", "powered by", "credit", "credits", "bot", "channel", "owner", "telegram"}
        return {
            k: clean_spam_value(v)
            for k, v in val.items()
            if str(k).strip().lower() not in blocked_keys
        }
    if isinstance(val, list):
        return [clean_spam_value(item) for item in val]
    if isinstance(val, str):
        val = html_lib.unescape(val)
        val = re.sub(r"⚡\s*Designed.*|powered by.*|t\.me/\S+|(?<!\w)@\w+", "", val, flags=re.IGNORECASE).strip()
        return val
    return val


def convert_html_or_text_to_json(raw_text, is_html=False):
    raw_text = raw_text.strip()

    # 1. Seedha valid JSON check karo
    try:
        parsed = json.loads(raw_text)
        return json.dumps(clean_spam_value(parsed), indent=2, ensure_ascii=False)
    except Exception:
        pass

    # 2. Agar HTML file hai ya HTML tags maujood hain
    looks_like_html = is_html or bool(re.search(r"<(html|body|div|table|tr|td|pre|p|span)\b", raw_text, re.IGNORECASE))
    if looks_like_html:
        parser = SmartHTMLParser()
        parser.feed(raw_text)
        parser.finalize()

        # Pehle check karo <pre> / <code> ke andar direct JSON hai kya
        for block in parser.pre_blocks:
            try:
                parsed = json.loads(html_lib.unescape(block))
                return json.dumps(clean_spam_value(parsed), indent=2, ensure_ascii=False)
            except Exception:
                pass

        # Raw HTML ke andar embedded JSON array/object check karo
        json_match = re.search(r"(\[\s*\{.*?\}\s*\]|\{\s*\"[^\"]+\"\s*:.*\})", raw_text, re.DOTALL)
        if json_match:
            try:
                parsed = json.loads(html_lib.unescape(json_match.group(1)))
                return json.dumps(clean_spam_value(parsed), indent=2, ensure_ascii=False)
            except Exception:
                pass

        lines = parser.lines
    else:
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    # 3. Extracted lines ko clean JSON records me convert karo
    spam_phrases = [
        "powered by", "designed by", "t.me/", "searches left",
        "done!", "join channel", "generated by", "copyright"
    ]

    records = []
    current_record = {}
    loose_items = []

    for line in lines:
        line = html_lib.unescape(line).strip()
        lower_line = line.lower()

        if not line or any(sp in lower_line for sp in spam_phrases):
            continue

        # Divider ya record header aane par naya record start karo
        if re.match(r"^(record|result|#)\s*\d+", lower_line) or re.match(r"^[-─━=]{3,}$", line):
            if current_record:
                records.append(current_record)
                current_record = {}
            continue

        key, value = None, None

        # Tab-separated cells (HTML table / flex spans)
        if "\t" in line:
            parts = [p.strip(" :") for p in line.split("\t") if p.strip(" :")]
            if len(parts) == 2 and len(parts[0]) <= 40:
                key, value = parts[0], parts[1]
            elif len(parts) > 2:
                loose_items.append(" | ".join(parts))
                continue

        # Colon-separated (Key: Value)
        if key is None and ":" in line:
            k, v = line.split(":", 1)
            k = k.strip(" •-*|")
            v = v.strip()
            if k and v and len(k) <= 40 and not k.lower().startswith(("http", "https")):
                key, value = k, v

        if key and value:
            clean_v = clean_spam_value(value)
            if not clean_v:
                continue
            # Duplicate key milne ka matlab naya record start ho gaya
            if key in current_record:
                records.append(current_record)
                current_record = {}
            current_record[key] = clean_v
        else:
            clean_line = clean_spam_value(line)
            if clean_line:
                loose_items.append(clean_line)

    if current_record:
        records.append(current_record)

    if records:
        output_obj = records[0] if len(records) == 1 else records
        return json.dumps(output_obj, indent=2, ensure_ascii=False)

    if loose_items:
        return json.dumps({"results": loose_items}, indent=2, ensure_ascii=False)

    return ""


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

        # Target bot ke sabhi incoming messages check karo (Document ko #1 priority)
        target_response = None
        done_seen_count = 0

        ignore_words = [
            "wait", "searching", "processing", "loading",
            "fetching", "scanning", "queued", "queue",
            "search #", "in progress", "please wait",
            "done!", "searches left", "credits left", "remaining"
        ]

        for _ in range(30):
            await asyncio.sleep(2)
            incoming_msgs = []
            async for log in client.get_chat_history(TARGET_BOT, limit=10):
                if log.id <= sent_req.id:
                    break
                if not log.outgoing:
                    incoming_msgs.append(log)

            if not incoming_msgs:
                continue

            # Priority 1: Agar koi HTML / JSON / TXT document aaya hai toh sabse pehle wahi uthao
            doc_msg = next((m for m in incoming_msgs if m.document), None)
            if doc_msg:
                target_response = doc_msg
                break

            # Priority 2: Agar file nahi hai, toh real text/JSON response dhoondho (Done/Queued chhod kar)
            valid_text_msg = None
            has_done_msg = False
            for m in incoming_msgs:
                text_content = (m.text or m.caption or "").strip()
                text_lower = text_content.lower()
                if not text_content:
                    continue
                if "done!" in text_lower or "searches left" in text_lower:
                    has_done_msg = True
                    continue
                if len(text_lower) < 200 and any(word in text_lower for word in ignore_words):
                    continue
                valid_text_msg = m
                break

            if valid_text_msg:
                target_response = valid_text_msg
                break

            # Agar "Done! Searches left" aa gaya aur file abhi tak nahi dikhi toh 2 cycles aur check karo
            if has_done_msg:
                done_seen_count += 1
                if done_seen_count >= 2:
                    break

        if not target_response:
            await anim_msg.edit_text("❌ **No Records Found / Timeout.** Please try again.")
            return asyncio.create_task(auto_delete_task(message, [anim_msg]))

        raw_text = ""
        is_html_file = False

        if target_response.document:
            file_name = (target_response.document.file_name or "").lower()
            is_html_file = file_name.endswith((".html", ".htm"))
            await anim_msg.edit_text("```ini\n📂 [READING DATA FILE...]\n```")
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

        # HTML ya Raw Text ko clean JSON me convert karo
        json_output = convert_html_or_text_to_json(raw_text, is_html=is_html_file)

        if not json_output:
            await anim_msg.edit_text("❌ **No Readable Data Found.**")
            return asyncio.create_task(auto_delete_task(message, [anim_msg]))

        json_output = json_output.replace("```", "'''")

        command_used = message.command[0].upper()
        header = f"**🗂️ {command_used} INTELLIGENCE REPORT**\n"
        footer = f"\n\n⚡ 𝐏𝐨𝐰𝐞𝐫𝐞𝐝 𝐁𝐲 : {SYSTEM_NAME}"

        await anim_msg.delete()

        # Clean plain code block (no red/green JSON highlighting)
        max_chunk = 3800
        sent_messages = []
        if len(json_output) > max_chunk:
            chunks = [json_output[i:i + max_chunk] for i in range(0, len(json_output), max_chunk)]
            for idx, chunk in enumerate(chunks, 1):
                part_msg = f"{header}*(Part {idx}/{len(chunks)})*\n```\n{chunk}\n```{footer}"
                msg = await message.reply_text(part_msg)
                sent_messages.append(msg)
                await asyncio.sleep(1)
        else:
            final_msg = f"{header}```\n{json_output}\n```{footer}"
            msg = await message.reply_text(final_msg)
            sent_messages.append(msg)

        # Silent auto-delete: 30s result, 60s user command
        asyncio.create_task(auto_delete_task(message, sent_messages))

    except Exception as e:
        logger.error(f"Lookup error: {e}")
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
