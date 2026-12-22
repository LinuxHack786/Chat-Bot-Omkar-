# Zoya Pro: AI Chat Bot + Group Management

Setup
1. Create a bot with @BotFather and run /setprivacy -> Disable.
2. Fill the values in `.env` (BOT_TOKEN, GEMINI_API_KEY, OWNER_ID, OWNER_USERNAME, SUPPORT_LINK, UPDATES_LINK).
3. pip install --no-cache-dir -r requirements.txt
4. python bot.py
5. Add the bot to your group as admin (delete messages, ban users, pin messages, add admins, change info).

Features
- AI chat in any language, file reading (/read), study mode, stylish fonts
- Group management: kick, ban, unban, mute, unmute, warn, pin, delete, promote, lock, rules, custom welcome
- Protect GC: auto delete of illegal content, blacklist words and users, Rose-style filters
- Owner panel (/panel): stats, broadcast, force subscribe, bot bans, groups, welcome photo, maintenance

Keep `data.json` when moving servers: it holds all settings.
