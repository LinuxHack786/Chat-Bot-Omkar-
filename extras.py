"""Fonts, modes and help menu data."""
import re

SMALL = "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ"
SKIP = re.compile(r"(<a [^>]*>.*?</a>|<[^>]+>|&#?\w+;|https?://\S+|[/@]\w+)", re.S)

def f(text):
    """Bot font: Capital -> bold, small -> small caps. Links, commands and tags stay."""
    parts = SKIP.split(text)
    for i in range(0, len(parts), 2):
        parts[i] = "".join(
            chr(0x1D400 + ord(c) - 65) if "A" <= c <= "Z"
            else SMALL[ord(c) - 97] if "a" <= c <= "z" else c for c in parts[i])
    return "".join(parts)

def _shift(text, upper, lower):
    return "".join(chr(upper + ord(c) - 65) if "A" <= c <= "Z"
                   else chr(lower + ord(c) - 97) if "a" <= c <= "z" else c for c in text)

def _table(text, letters):
    return "".join(letters[ord(c) - 97] if "a" <= c <= "z" else c for c in text.lower())

def all_fonts(t):
    ranges = [(0x1D400, 0x1D41A), (0x1D4D0, 0x1D4EA), (0x1D56C, 0x1D586), (0x1D5D4, 0x1D5EE),
              (0x1D608, 0x1D622), (0x1D670, 0x1D68A), (0x24B6, 0x24D0), (0x1F130, 0x1F130),
              (0x1F150, 0x1F150), (0x1F170, 0x1F170)]
    out = [_shift(t, a, b) for a, b in ranges]
    holes = dict(zip("CHNPQRZ", "ℂℍℕℙℚℝℤ"))
    out.append("".join(holes.get(c) or _shift(c, 0x1D538, 0x1D552) for c in t))
    out.append(_table(t, SMALL))
    out.append("\u200c".join(_shift(t.upper(), 0x1F1E6, 0x1F1E6)))
    for letters in ("ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖqʳˢᵗᵘᵛʷˣʸᶻ", "ꪖ᥇ᥴᦔꫀᠻᧁꫝ𝓲𝓳𝘬ꪶꪑꪀꪮρ𝘲𝘳𝘴𝓽ꪊꪜ᭙᥊ꪗƺ",
                    "ᗩᗷᑕᗪEᖴGᕼIᒍKᒪᗰᑎOᑭᑫᖇᔕTᑌᐯᗯ᙭Yᘔ", "αв¢∂єƒgнιנкℓмησρqяѕтυνωχуz",
                    "卂乃匚ᗪ乇千Ꮆ卄丨ﾌҜㄥ爪几ㄖ卩Ɋ尺丂ㄒㄩᐯ山乂ㄚ乙", "ꍏꌃꏳꀷꏂꎇꁅꀍꀤꀭꀘ꒒ꎭꈤꂦꉣꆰꋪꌗ꓄ꀎꏝꅏꉧꌦꁴ",
                    "ąცƈɖɛʄɠɧıʝƙƖɱŋơ℘զཞʂɬųʋῳҳყʑ"):
        out.append(_table(t, letters))
    for mark in ("\u0336", "\u0332", "\u0324", "\u030a", "\u033a", "\u20e0"):
        out.append("".join(c + mark for c in t))
    return out

MODES = {
    "chat": ("Chat Mode", "", "Be warm, polite and clear."),
    "study": ("Study Mode", "Ask any doubt. I explain it simply, step by step.",
              "You are a patient study tutor. Explain clearly in short steps with a tiny example."),
}

CATS = {"tools": "💬 Chat Bot", "admin": "👮 Group Management", "prot": "🛡 Protect & Filters"}

ADM = "Admin only. Reply to a member, mention them (@username) or send their ID."
ACT = "Reply to someone, mention them (@username) or send their ID."
# key ~ category ~ title ~ command ~ how to use ~ example ~ RUN NOW works (1/0)
_RAW = """
setwelcome~admin~👋 Welcome Messages~/setwelcome <text>~Admins set a custom welcome. Use {name} for the new member.~/setwelcome Welcome {name}, read the /rules!~0
welcome~admin~🎉 Welcome Switch~/welcome on, off or reset~Admins turn the welcome on or off, or bring back my default one.~/welcome off~0
poll~admin~📊 Group Poll~/poll question | option 1 | option 2~Make a poll with 2 to 10 options, separated by the | sign.~/poll Pizza or burger? | Pizza | Burger~0
active~admin~🏆 Most Active~/active~I show the members who send the most messages.~/active~1
kick~admin~👢 Kick~/kick~{ADM} I remove them from the group.~/kick @member~0
ban~admin~🚫 Ban~/ban~{ADM}~/ban @member~0
unban~admin~✅ Unban~/unban~{ADM}~/unban 123456789~0
mute~admin~🔇 Mute~/mute <minutes>~{ADM} Add minutes, 10 is the default.~/mute @member 30~0
unmute~admin~🔊 Unmute~/unmute~{ADM}~/unmute @member~0
warn~admin~⚠️ Warn~/warn~{ADM} Three warnings mean a ban.~/warn @member~0
unwarn~admin~🧽 Clear Warnings~/unwarn~{ADM}~/unwarn @member~0
pin~admin~📌 Pin~/pin~Admin only. Reply to the message you want to pin.~/pin~0
unpin~admin~📍 Unpin~/unpin~Admin only. Reply to the pinned message.~/unpin~0
del~admin~🗑 Delete~/del~Admin only. Reply to a message to delete it.~/del~0
promote~admin~⭐ Promote~/promote~{ADM}~/promote @member~0
demote~admin~⬇️ Demote~/demote~{ADM}~/demote @member~0
lock~admin~🔒 Lock Chat~/lock~Admin only. Nobody can send messages until you unlock.~/lock~0
unlock~admin~🔓 Unlock Chat~/unlock~Admin only. Lets everyone talk again.~/unlock~0
rules~admin~📜 Rules~/rules~Shows the group rules.~/rules~1
setrules~admin~📝 Set Rules~/setrules <text>~Admin only. Saves the group rules.~/setrules Be kind to everyone~0
protect~prot~🛡 Protect GC~/protect~Admins turn GC protection on or off. I delete illegal content, warn the sender and call the admins for risky talk.~/protect off~1
blacklist~prot~⛔ Blacklist~/blacklist <word>~Admin only. Blocks a word, or reply to a user to block them.~/blacklist spamword~0
unblacklist~prot~♻️ Unblacklist~/unblacklist <word>~Admin only. Unblocks a word or a user.~/unblacklist spamword~0
blacklisted~prot~📋 Blacklist View~/blacklisted~Admin only. Shows blocked words.~/blacklisted~0
filter~prot~🧷 Filter~/filter <word>~Admin only. Reply to a sticker, photo, GIF or text with /filter word. When someone says the word, I send it back. Or write /filter word reply text.~/filter hello Hello {first}!~0
filters~prot~📚 All Filters~/filters~Shows every filter saved in this group.~/filters~1
stop~prot~🛑 Remove Filter~/stop <word>~Admin only. Deletes one filter.~/stop hello~0
stopall~prot~🧹 Remove All Filters~/stopall~Admin only. Deletes every filter in this group.~/stopall~0
ask~tools~💬 Ask Me~/ask <question>~Ask me anything. In groups, say my name or reply to me.~/ask Why is the sky blue?~0
reset~tools~🧹 Reset Memory~/reset~I forget our chat so far.~/reset~0
mode~tools~🎛 Mode~/mode~Switch Savage or Study mode. Tap it again to switch off.~/mode~1
font~tools~🔤 Fonts~/font <text>~Pick a stylish font for your text.~/font Zoya~0
read~tools~📄 Read File~/read~Reply to a file with /read and I explain it.~/read~0
panel~tools~👑 Owner Panel~/panel~Owner only. Open it in my DM.~/panel~0
broadcast~tools~📢 Broadcast~/broadcast~Owner only. Reply to a message to send it to all chats.~/broadcast~0
"""
COMMANDS = {}
for _line in _RAW.strip().splitlines():
    _k, _cat, _title, _cmd, _how, _ex, _run = _line.split("~")
    COMMANDS[_k] = {"cat": _cat, "title": _title, "cmd": _cmd, "ex": _ex, "run": _run == "1",
                    "how": _how.replace("{ACT}", ACT).replace("{ADM}", ADM)}
DESC = {"start": "👋 Say hello to Zoya", "help": "📚 All commands", **{k: v["title"] for k, v in COMMANDS.items()}}
