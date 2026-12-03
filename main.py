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
# 🧩 BUILT-IN HTML / JSON PARSER -> YAML STYLE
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
        blocked_keys = {
            "developer", "powered_by", "powered by", "credit", "credits",
            "bot", "channel", "owner", "telegram", "status", "success", "message"
        }
        cleaned = {}
        for k, v in val.items():
            if str(k).strip().lower() in blocked_keys:
                continue
            cv = clean_spam_value(v)
            if cv not in (None, "", [], {}):
                cleaned[k] = cv
        return cleaned
    if isinstance(val, list):
        items = [clean_spam_value(item) for item in val]
        return [i for i in items if i not in (None, "", [], {})]
    if isinstance(val, str):
        val = html_lib.unescape(val)
        val = re.sub(r"⚡\s*Designed.*|powered by.*|t\.me/\S+|(?<!\w)@\w+", "", val, flags=re.IGNORECASE).strip()
        return val
    return val


def extract_structured_data(raw_text, is_html=False):
    raw_text = raw_text.strip()

    # 1. Seedha valid JSON check karo
    try:
        return clean_spam_value(json.loads(raw_text))
    except Exception:
        pass

    # 2. HTML file ya HTML tags parse karo
    looks_like_html = is_html or bool(re.search(r"<(html|body|div|table|tr|td|pre|p|span)\b", raw_text, re.IGNORECASE))
    if looks_like_html:
        parser = SmartHTMLParser()
        parser.feed(raw_text)
        parser.finalize()

        for block in parser.pre_blocks:
            try:
                return clean_spam_value(json.loads(html_lib.unescape(block)))
            except Exception:
                pass

        json_match = re.search(r"(\[\s*\{.*?\}\s*\]|\{\s*\"[^\"]+\"\s*:.*\})", raw_text, re.DOTALL)
        if json_match:
            try:
                return clean_spam_value(json.loads(html_lib.unescape(json_match.group(1))))
            except Exception:
                pass

        lines = parser.lines
    else:
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    # 3. Extracted lines ko structured records me badlo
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

        if re.match(r"^(record|result|#)\s*\d+", lower_line) or re.match(r"^[-─━=]{3,}$", line):
            if current_record:
                records.append(current_record)
                current_record = {}
            continue

        key, value = None, None

        if "\t" in line:
            parts = [p.strip(" :") for p in line.split("\t") if p.strip(" :")]
            if len(parts) == 2 and len(parts[0]) <= 40:
                key, value = parts[0], parts[1]
            elif len(parts) > 2:
                loose_items.append(" | ".join(parts))
                continue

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
        return records[0] if len(records) == 1 else records
    if loose_items:
        return {"Results": loose_items}
    return None


def format_yaml_block(data):
    if not data:
        return ""

    # Common top-level wrapper keys ko unwrap karo (jaise {"data": [...]})
    if isinstance(data, dict) and len(data) == 1:
        only_key = next(iter(data))
        if str(only_key).lower() in ("data", "result", "results", "records") and isinstance(data[only_key], (list, dict)):
            data = data[only_key]

    def render_dict(d, indent=2):
        lines = []
        pad = " " * indent
        mobile_icon_used = False
        for k, v in d.items():
            key_str = str(k).strip()
            key_lower = key_str.lower()

            if isinstance(v, dict):
                lines.append(f"{pad}# ♦ {key_str}")
                lines.extend(render_dict(v, indent + 2))
            elif isinstance(v, list):
                if all(not isinstance(x, (dict, list)) for x in v):
                    for idx, item in enumerate(v, 1):
                        label = key_str if idx == 1 else f"{key_str} {idx}"
                        prefix = "📞" if ("mobile" in key_lower or "phone" in key_lower) and not mobile_icon_used else "•"
                        if prefix == "📞":
                            mobile_icon_used = True
                        lines.append(f"{pad}{prefix} {label}: {item}")
                else:
                    lines.append(f"{pad}# ♦ {key_str}")
                    for idx, item in enumerate(v, 1):
                        lines.append(f"{pad}  Record {idx}:")
                        if isinstance(item, dict):
                            lines.extend(render_dict(item, indent + 4))
                        else:
                            lines.append(f"{pad}    • {item}")
            else:
                prefix = "•"
                if ("mobile" in key_lower or "phone" in key_lower) and not mobile_icon_used:
                    prefix = "📞"
                    mobile_icon_used = True
                lines.append(f"{pad}{prefix} {key_str}: {v}")
        return lines

    output_lines = []
    if isinstance(data, list):
        for idx, rec in enumerate(data, 1):
            output_lines.append(f"Record {idx}:")
            output_lines.append("  # ♦ Details")
            if isinstance(rec, dict):
                output_lines.extend(render_dict(rec, indent=2))
            else:
                output_lines.append(f"  • {rec}")
            output_lines.append("")
    elif isinstance(data, dict):
        output_lines.append("Record 1:")
        output_lines.append("  # ♦ Details")
        output_lines.extend(render_dict(data, indent=2))
    else:
        output_lines.append("# ♦ Details")
        output_lines.append(f"• {data}")

    return "\n".join(output_lines).strip().replace("```", "'''")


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

            doc_msg = next((m for m in incoming_msgs if m.document), None)
            if doc_msg:
                target_response = doc_msg
                break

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

        # Data extract karke clean white + sky-blue YAML format me badlo
        structured_data = extract_structured_data(raw_text, is_html=is_html_file)
        formatted_output = format_yaml_block(structured_data)

        if not formatted_output:
            await anim_msg.edit_text("❌ **No Readable Data Found.**")
            return asyncio.create_task(auto_delete_task(message, [anim_msg]))

        command_used = message.command[0].upper()
        header = f"**🗂️ {command_used} INTELLIGENCE REPORT**\n"
        footer = f"\n\n⚡ 𝐏𝐨𝐰𝐞𝐫𝐞𝐝 𝐁𝐲 : {SYSTEM_NAME}"

        await anim_msg.delete()

        # ```yaml block -> White keys + Sky-Blue numbers + Grey # headers
        max_chunk = 3800
        sent_messages = []
        if len(formatted_output) > max_chunk:
            chunks = [formatted_output[i:i + max_chunk] for i in range(0, len(formatted_output), max_chunk)]
            for idx, chunk in enumerate(chunks, 1):
                part_msg = f"{header}*(Part {idx}/{len(chunks)})*\n```yaml\n{chunk}\n```{footer}"
                msg = await message.reply_text(part_msg)
                sent_messages.append(msg)
                await asyncio.sleep(1)
        else:
            final_msg = f"{header}```yaml\n{formatted_output}\n```{footer}"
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
