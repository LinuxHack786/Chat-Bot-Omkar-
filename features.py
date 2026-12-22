"""Social, entertainment, games and Rose-style filters."""

import hashlib, html, json, logging, random, re, time

from datetime import date

from telegram import InlineKeyboardMarkup as Kb

from telegram.constants import ParseMode

from telegram.error import TelegramError

from telegram.ext import CommandHandler, MessageHandler, filters

log = logging.getLogger("zoya.features")

S = None

HTML = ParseMode.HTML

FILTER_ADMIN_ONLY = True   # False lets every member add filters

MAX_FILTERS = 50

async def adm(update):
    m, c = update.effective_message, update.effective_chat
    if c.type == "private":
        await S.say(update, "This works only in groups.")
        return False
    if (m.sender_chat and m.sender_chat.id == c.id) or await S.is_admin(c, update.effective_user.id):
        return True
    await S.say(update, "Only group admins can do this.")
    return False

def link(uid, name):
    return f'<a href="tg://user?id={uid}">{html.escape(name)}</a>'

def board(chat_id):
    return S.db["act"].get(str(chat_id), {})

async def active(update, ctx):
    top = sorted(board(update.effective_chat.id).items(), key=lambda x: -x[1][1])[:10]
    if not top:
        return await S.say(update, "No data yet. Start chatting!")
    await S.say(update, "🏆 <b>Most Active</b>\n\n" + "\n".join(
        f"{i}. {html.escape(v[0])} — {v[1]} msgs" for i, (_, v) in enumerate(top, 1)))

async def setwelcome(update, ctx):
    if not await adm(update):
        return
    text = update.effective_message.text.partition(" ")[2].strip()
    if not text:
        return await S.say(update, "Write the welcome text. Use {name} for the new member.")
    S.db["wel"][str(update.effective_chat.id)] = {"on": True, "text": text[:500]}
    S.save()
    await S.say(update, "✅ Welcome message saved.")

async def welcome_switch(update, ctx):
    if not await adm(update):
        return
    arg, cid = (ctx.args[0].lower() if ctx.args else ""), str(update.effective_chat.id)
    if arg not in ("on", "off", "reset"):
        return await S.say(update, "Use: /welcome on, off or reset")
    if arg == "reset":
        S.db["wel"].pop(cid, None)
    else:
        S.db["wel"].setdefault(cid, {"on": True, "text": None})["on"] = arg == "on"
    S.save()
    await S.say(update, f"✅ Welcome: {arg}")

async def poll(update, ctx):
    parts = [p.strip() for p in update.effective_message.text.partition(" ")[2].split("|") if p.strip()]
    if len(parts) < 3 or len(parts) > 11:
        return await S.say(update, "Use: /poll question | option 1 | option 2")
    await update.effective_chat.send_poll(parts[0][:300], [p[:100] for p in parts[1:]], is_anonymous=False)

KINDS = ("sticker", "animation", "photo", "video", "video_note", "voice", "audio", "document")

def pack(msg):
    for k in KINDS:
        v = getattr(msg, k)
        if v:
            return {"k": k, "f": (v[-1] if k == "photo" else v).file_id, "c": msg.caption or ""}
    return {"k": "text", "f": "", "c": msg.text or ""} if msg.text else None

def keyword(rest):
    rest = rest.strip()
    if rest.startswith('"') and '"' in rest[1:]:
        kw, _, tail = rest[1:].partition('"')
        return kw.strip().lower(), tail.strip()
    kw, _, tail = rest.partition(" ")
    return kw.lower(), tail.strip()

async def send_filter(m, fl, u):
    text = html.escape(fl["c"]).replace("{first}", html.escape(u.first_name)).replace("{mention}", S.mention(u))
    cap = f"<blockquote>{text}</blockquote>" if text else None
    if fl["k"] == "text":
        return await m.reply_text(cap, parse_mode=HTML)
    extra = {"caption": cap, "parse_mode": HTML} if cap and fl["k"] not in ("sticker", "video_note") else {}
    await getattr(m, "reply_" + fl["k"])(fl["f"], **extra)

async def add_filter(update, ctx):
    m, c = update.effective_message, update.effective_chat
    if FILTER_ADMIN_ONLY and not await adm(update):
        return
    kw, tail = keyword(m.text.partition(" ")[2])
    data = pack(m.reply_to_message) if m.reply_to_message else ({"k": "text", "f": "", "c": tail} if tail else None)
    if not kw or not data:
        return await S.say(update, "Reply to a sticker, photo or text with /filter word\nOr: /filter word reply text")
    store = S.db["filters"].setdefault(str(c.id), {})
    if len(store) >= MAX_FILTERS and kw not in store:
        return await S.say(update, f"Limit reached: {MAX_FILTERS} filters per group.")
    store[kw] = data
    S.save()
    await S.say(update, f"✅ Filter saved: <b>{html.escape(kw)}</b>")

async def list_filters(update, ctx):
    store = S.db["filters"].get(str(update.effective_chat.id), {})
    await S.say(update, "📚 <b>Filters</b>\n\n" + "\n".join("• " + html.escape(k) for k in store) if store
                else "No filters yet. Admins can add one with /filter word")

async def stop_filter(update, ctx):
    if not await adm(update):
        return
    kw, _ = keyword(update.effective_message.text.partition(" ")[2])
    if S.db["filters"].get(str(update.effective_chat.id), {}).pop(kw, None) is None:
        return await S.say(update, "I don’t have that filter.")
    S.save()
    await S.say(update, "✅ Filter removed.")

async def stop_all(update, ctx):
    if await adm(update):
        S.db["filters"].pop(str(update.effective_chat.id), None)
        S.save()
        await S.say(update, "✅ All filters removed.")

async def group_text(update, ctx):
    m, c, u = update.effective_message, update.effective_chat, update.effective_user
    if not u or u.is_bot or m.sender_chat:
        return
    text = m.text or m.caption or ""
    if text.startswith("/"):
        return
    b = S.db["act"].setdefault(str(c.id), {})
    rec = b.setdefault(str(u.id), [u.first_name[:20], 0])
    rec[0], rec[1] = u.first_name[:20], rec[1] + 1
    if len(b) > 300:
        b.pop(min(b, key=lambda k: b[k][1]))
    S.touch()
    for kw, fl in list(S.db["filters"].get(str(c.id), {}).items()):
        if text and re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", text, re.I):
            return await send_filter(m, fl, u)

def setup(app, shared):
    global S
    S = shared
    cmds = {"active": active, "setwelcome": setwelcome, "welcome": welcome_switch, "poll": poll,
            "filter": add_filter, "filters": list_filters, "stop": stop_filter, "stopall": stop_all}
    for name, fn in cmds.items():
        app.add_handler(CommandHandler(name, fn))
    app.add_handler(MessageHandler(filters.ChatType.GROUPS & (filters.TEXT | filters.CAPTION) & ~filters.COMMAND
                                   & ~filters.StatusUpdate.ALL, group_text), group=5)
    return cmds
