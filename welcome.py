from telegram import Update
from telegram.ext import ContextTypes

import database as db


async def welcome_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    message = update.effective_message
    settings = db.get_group_settings(chat.id)

    if not settings["welcome_enabled"]:
        return

    for member in message.new_chat_members:
        if member.id == context.bot.id:
            # خود ربات به گروه اضافه شد
            db.ensure_group(chat.id, chat.title or "")
            await message.reply_text(
                "سلام! من ربات مدیریت گروه Mahdey هستم 🤖\n"
                "برای اینکه بتونم کارم رو درست انجام بدم، لطفاً من رو ادمین گروه کنید "
                "(حداقل با دسترسی‌های حذف پیام، بن/سکوت کاربران و پین کردن پیام).\n\n"
                "برای دیدن راهنما دستور /help رو بفرستید یا برای باز کردن پنل مدیریت، /panel رو بزنید."
            )
            continue

        name = member.full_name or (f"@{member.username}" if member.username else str(member.id))
        text = settings["welcome_text"].format(name=name, group=chat.title or "")
        await message.reply_text(text)
