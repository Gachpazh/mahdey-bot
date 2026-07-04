from telegram import Update
from telegram.ext import ContextTypes

import database as db
from helpers import display_name


async def track_activity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """برای هر پیام معمولی در گروه، شمارنده فعالیت کاربر را یک واحد افزایش می‌دهد."""
    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat
    if not message or not user or not chat or chat.type == "private":
        return
    db.bump_activity(chat.id, user.id, user.full_name or "", user.username or "")


async def cmd_ranking(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    top = db.get_top_users(chat.id, limit=10)
    if not top:
        await update.effective_message.reply_text("هنوز آماری از فعالیت کاربران ثبت نشده است.")
        return

    medals = ["🥇", "🥈", "🥉"]
    lines = ["🏆 <b>رتبه‌بندی فعال‌ترین اعضای گروه</b>\n"]
    for idx, row in enumerate(top):
        prefix = medals[idx] if idx < 3 else f"{idx + 1}."
        name = f"@{row['username']}" if row["username"] else (row["full_name"] or str(row["user_id"]))
        lines.append(f"{prefix} {name} — {row['message_count']} پیام")

    await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")


async def cmd_myrank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    rank, count, total = db.get_user_rank(chat.id, user.id)
    if rank is None:
        await update.effective_message.reply_text("هنوز پیامی از شما ثبت نشده است.")
        return
    await update.effective_message.reply_text(
        f"📊 {display_name(user)} عزیز، رتبه شما: {rank} از {total}\nتعداد پیام‌ها: {count}"
    )
