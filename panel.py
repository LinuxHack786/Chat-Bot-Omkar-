"""Owner panel, force-subscribe, bot-level bans and maintenance mode."""
import asyncio, html, time
from telegram import Update, InlineKeyboardButton as Btn, InlineKeyboardMarkup as Kb
from telegram.constants import ParseMode
from telegram.error import Forbidden, RetryAfter, TelegramError
from telegram.ext import (ApplicationHandlerStop, CallbackQueryHandler, ChatMemberHandler,
                          CommandHandler, MessageHandler, TypeHandler, filters)

S = None
COL = ("primary", "success", "danger")
seen = {}

def b(label, data=None, url=None, i=0):
    return Btn(S.f(label), callback_data=data, url=url, style=COL[i % 3])

def grid(items, per=2):
    btns = [b(l, d, i=i) for i, (l, d) in enumerate(items)]
    return [btns[i:i + per] for i in range(0, len(btns), per)]

def home():
    return [[b("🔙 Back", "pn:main")]]

def kind(v):
    return v if isinstance(v, str) else v.get("t", "private")

def title(v):
    return "" if isinstance(v, str) else v.get("n", "")

async def say(message, text, kb=None):
    await message.reply_text(S.q(text), parse_mode=ParseMode.HTML, reply_markup=kb)

async def edit(query, text, kb):
    try:
        await query.edit_message_text(S.q(text), parse_mode=ParseMode.HTML, reply_markup=Kb(kb))
    except TelegramError:
        pass

# ---------- gate: bans, maintenance, force-subscribe ----------
async def missing(ctx, uid):
    out = []
    for ch in S.db["fsub"]["chans"]:
        hit = seen.get((uid, ch["id"]))
        if hit and time.monotonic() - hit[1] < 60:
            ok = hit[0]
        else:
            try:
                ok = (await ctx.bot.get_chat_member(ch["id"], uid)).status in (
                    "member", "administrator", "creator", "restricted")
            except TelegramError:
                ok = True  # can't check (bot removed?) so don't lock people out
            seen[(uid, ch["id"])] = (ok, time.monotonic())
        if not ok:
            out.append(ch)
    return out

async def join_prompt(message, miss):
    rows = [[b("Join " + c["title"], url=c["link"])] for c in miss if c.get("link")]
    rows.append([b("✅ I Joined", "fs:check", i=1)])
    await say(message, "🔒 Join our channel first to use me, then tap the button below.", Kb(rows))

async def gate(update, ctx):
    u, c = update.effective_user, update.effective_chat
    if not u or not c or S.is_owner(u):
        return
    private = c.type == "private"
    if u.id in S.db["banned"] or (S.db["maint"] and not private):
        raise ApplicationHandlerStop
    if S.db["maint"]:
        if update.message:
            await say(update.message, "🛠 I’m under maintenance. Please come back soon.")
        raise ApplicationHandlerStop
    cb = update.callback_query
    if not private or not S.db["fsub"]["on"] or (cb and cb.data == "fs:check"):
        return
    miss = await missing(ctx, u.id)
    if not miss:
        return
    if cb:
        await cb.answer("Join the channel first!", show_alert=True)
    elif update.message:
        await join_prompt(update.message, miss)
    raise ApplicationHandlerStop

async def fs_check(update, ctx):
    query = update.callback_query
    for k in [k for k in seen if k[0] == query.from_user.id]:
        seen.pop(k)
    miss = await missing(ctx, query.from_user.id)
    if miss:
        return await query.answer("You haven’t joined yet!", show_alert=True)
    await query.answer("Verified ✅")
    await edit(query, "✅ Verified. Welcome aboard!", [])
    await S.welcome(update, ctx, query.from_user)

# ---------- panel ----------
def main_kb():
    return grid([("📊 Stats", "pn:stats"), ("📢 Broadcast", "pn:bc"), ("🔒 Force Sub", "pn:fs"),
                 ("🚫 Bans", "pn:ban"), ("👥 Groups", "pn:gr:0"), ("🖼 Welcome Pic", "pn:pic"),
                 (("🟢 Maintenance Off" if S.db["maint"] else "🛠 Maintenance On"), "pn:maint"),
                 ("❌ Close", "pn:close")])

async def panel_cmd(update, ctx):
    if not S.is_owner(update.effective_user) or update.effective_chat.type != "private":
        return
    await say(update.effective_message, "<b>👑 Owner Panel</b>\n\nControl everything from here.", Kb(main_kb()))

def fs_view():
    fs = S.db["fsub"]
    rows = [(("🔴 Turn Off" if fs["on"] else "🟢 Turn On"), "pn:fst"), ("➕ Add Channel", "pn:fsa")]
    rows += [(f"🗑 {c['title'][:20]}", f"pn:fsr:{i}") for i, c in enumerate(fs["chans"])]
    text = (f"<b>🔒 Force Sub</b>\n\nStatus: {'ON' if fs['on'] else 'OFF'}\nChannels: {len(fs['chans'])}\n\n"
            "Make me admin in the channel first. Applies in private chats.")
    return text, grid(rows) + home()

async def panel_tap(update, ctx):
    query = update.callback_query
    if not S.is_owner(query.from_user):
        return await query.answer("Owner only.", show_alert=True)
    await query.answer()
    d = query.data.split(":")[1:]
    act, db = d[0], S.db
    ctx.user_data.pop("await", None)
    if act == "main":
        await edit(query, "<b>👑 Owner Panel</b>\n\nControl everything from here.", main_kb())
    elif act == "close":
        await query.message.delete()
    elif act == "stats":
        chats = db["chats"].values()
        users = sum(kind(v) == "private" for v in chats)
        text = (f"<b>📊 Stats</b>\n\nUsers: {users}\nGroups: {len(db['chats']) - users}\n"
                f"Banned: {len(db['banned'])}\nForce sub: {'ON' if db['fsub']['on'] else 'OFF'}\n"
                f"Maintenance: {'ON' if db['maint'] else 'OFF'}")
        await edit(query, text, home())
    elif act == "bc":
        if len(d) == 1:
            await edit(query, "<b>📢 Broadcast</b>\n\nWho should get it?",
                       grid([("👥 Everyone", "pn:bc:all"), ("👤 Users", "pn:bc:users"),
                             ("🏘 Groups", "pn:bc:groups")]) + home())
        else:
            ctx.user_data["await"] = "bc:" + d[1]
            await edit(query, "Send the message now (text, photo, anything). Tap Back to cancel.", home())
    elif act == "fs":
        await edit(query, *fs_view())
    elif act == "fst":
        db["fsub"]["on"] = not db["fsub"]["on"]
        S.save()
        await edit(query, *fs_view())
    elif act == "fsa":
        ctx.user_data["await"] = "fsa"
        await edit(query, "Send the channel @username or its numeric ID. I must be admin there.",
                   [[b("🔙 Back", "pn:fs")]])
    elif act == "fsr":
        chans = db["fsub"]["chans"]
        if int(d[1]) < len(chans):
            chans.pop(int(d[1]))
            S.save()
        await edit(query, *fs_view())
    elif act == "ban":
        text = f"<b>🚫 Bans</b>\n\nBanned users: {len(db['banned'])}"
        await edit(query, text, grid([("🚫 Ban User", "pn:bn"), ("✅ Unban User", "pn:ub")]) + home())
    elif act in ("bn", "ub"):
        ctx.user_data["await"] = act
        await edit(query, "Send the user ID.", [[b("🔙 Back", "pn:ban")]])
    elif act == "pic":
        ctx.user_data["await"] = "pic"
        await edit(query, "Send the new welcome photo.", home())
    elif act == "maint":
        db["maint"] = not db["maint"]
        S.save()
        await edit(query, "<b>👑 Owner Panel</b>", main_kb())
    elif act in ("gr", "lv"):
        if act == "lv":
            try:
                await ctx.bot.leave_chat(int(d[1]))
            except TelegramError:
                pass
            db["chats"].pop(d[1], None)
            S.save()
        page = int(d[1]) if act == "gr" else 0
        groups = [(k, v) for k, v in db["chats"].items() if kind(v) != "private"]
        part = groups[page * 8:(page + 1) * 8]
        rows = [(f"🚪 {title(v)[:22] or k}", f"pn:lv:{k}") for k, v in part]
        nav = ([("⬅️ Prev", f"pn:gr:{page - 1}")] if page else []) + \
              ([("Next ➡️", f"pn:gr:{page + 1}")] if len(groups) > (page + 1) * 8 else [])
        await edit(query, f"<b>👥 Groups ({len(groups)})</b>\n\nTap one to leave it.",
                   grid(rows, 1) + grid(nav) + home())

async def targets(kindname):
    return [int(k) for k, v in S.db["chats"].items()
            if kindname == "all" or (kind(v) == "private") == (kindname == "users")]

async def awaited(update, ctx):
    """Owner's next private message after tapping a panel button."""
    m, step = update.effective_message, ctx.user_data.get("await")
    if not step or not S.is_owner(update.effective_user):
        return
    ctx.user_data.pop("await")
    if m.text and m.text.startswith("/"):
        return
    await act_on(update, ctx, m, step)
    raise ApplicationHandlerStop

async def act_on(update, ctx, m, step):
    if step.startswith("bc:"):
        await say(m, "📢 Sending...")
        sent = failed = 0
        for cid in await targets(step[3:]):
            try:
                await m.copy(cid)
                sent += 1
            except RetryAfter as e:
                await asyncio.sleep(getattr(e.retry_after, "total_seconds", lambda: e.retry_after)() + 1)
            except Forbidden:
                S.db["chats"].pop(str(cid), None)
                failed += 1
            except TelegramError:
                failed += 1
            await asyncio.sleep(0.05)
        S.save()
        await say(m, f"✅ Done.\nSent: {sent}\nFailed: {failed}", Kb(home()))
    elif step == "fsa":
        try:
            target = m.text.strip()
            chat = await ctx.bot.get_chat(int(target) if target.lstrip('-').isdigit() else target)
            me = await ctx.bot.get_chat_member(chat.id, ctx.bot.id)
            if me.status not in ("administrator", "creator"):
                raise TelegramError("not admin")
            link = f"https://t.me/{chat.username}" if chat.username else await ctx.bot.export_chat_invite_link(chat.id)
            S.db["fsub"]["chans"].append({"id": chat.id, "title": chat.title or "Channel", "link": link})
            S.save()
            await say(m, "✅ Channel added.", Kb([[b("🔙 Force Sub", "pn:fs")]]))
        except (TelegramError, AttributeError):
            await say(m, "❌ I couldn’t use that channel. Check the name and make me admin.", Kb(home()))
    elif step in ("bn", "ub"):
        uid = (m.text or "").strip()
        if not uid.lstrip("-").isdigit():
            return await say(m, "❌ Send a numeric user ID.", Kb(home()))
        uid, banned = int(uid), S.db["banned"]
        if step == "bn" and uid not in banned:
            banned.append(uid)
        if step == "ub" and uid in banned:
            banned.remove(uid)
        S.save()
        await say(m, "✅ Done.", Kb(home()))
    elif step == "pic":
        if not m.photo:
            return await say(m, "❌ Send a photo.", Kb(home()))
        S.db["photo"] = m.photo[-1].file_id
        S.save()
        await say(m, "✅ Welcome photo updated.", Kb(home()))

async def my_chat(update, ctx):
    ev = update.my_chat_member
    if ev.new_chat_member.status in ("kicked", "left"):
        S.db["chats"].pop(str(ev.chat.id), None)
        S.save()

def setup(app, shared):
    global S
    S = shared
    for key, val in (("fsub", {"on": False, "chans": []}), ("banned", []), ("maint", False), ("photo", None)):
        S.db.setdefault(key, val)
    app.add_handler(TypeHandler(Update, gate), group=-3)
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & ~filters.StatusUpdate.ALL, awaited), group=-1)
    app.add_handler(CommandHandler("panel", panel_cmd))
    app.add_handler(CallbackQueryHandler(panel_tap, pattern=r"^pn:"))
    app.add_handler(CallbackQueryHandler(fs_check, pattern=r"^fs:check$"))
    app.add_handler(ChatMemberHandler(my_chat, ChatMemberHandler.MY_CHAT_MEMBER))
