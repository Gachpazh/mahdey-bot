"""
اکشن‌های مدیریتی که با ریپلای روی یک پیام و نوشتن یک کلمه فعال می‌شوند.
مثال: روی پیام کسی ریپلای کن و بنویس «پین» تا آن پیام پین شود.
"""
from telegram import Update, ChatPermissions
from telegram.ext import ContextTypes

import database as db
from helpers import is_user_admin, is_bot_admin, parse_duration, mention_html


async def require_admin_and_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """بررسی‌های مشترک: کاربر باید ادمین باشد و پیام باید ریپلای به پیام دیگری باشد."""
    message = update.effective_message
    if not await is_user_admin(update, context):
        await message.reply_text("⛔️ این دستور فقط برای ادمین‌های گروه است.")
        return None
    if not message.reply_to_message:
        await message.reply_text("ℹ️ لطفاً روی پیام موردنظر ریپلای کنید و سپس دستور را بفرستید.")
        return None
    return message.reply_to_message


async def cmd_pin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await require_admin_and_reply(update, context)
    if not target:
        return
    if not await is_bot_admin(update, context):
        await update.effective_message.reply_text("⛔️ من باید ادمین گروه باشم تا بتوانم پین کنم.")
        return
    try:
        await target.pin()
        await update.effective_message.reply_text("📌 پیام با موفقیت پین شد.")
    except Exception as e:
        await update.effective_message.reply_text(f"خطا در پین کردن: {e}")


async def cmd_unpin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await require_admin_and_reply(update, context)
    if not target:
        return
    try:
        await target.unpin()
        await update.effective_message.reply_text("📌 پیام آنپین شد.")
    except Exception as e:
        await update.effective_message.reply_text(f"خطا در آنپین کردن: {e}")


async def cmd_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await require_admin_and_reply(update, context)
    if not target:
        return
    try:
        await target.delete()
        await update.effective_message.delete()
    except Exception as e:
        await update.effective_message.reply_text(f"خطا در حذف پیام: {e}")


async def cmd_warn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await require_admin_and_reply(update, context)
    if not target:
        return
    chat_id = update.effective_chat.id
    user = target.from_user
    count = db.add_warn(chat_id, user.id)
    settings = db.get_group_settings(chat_id)
    limit = settings["warn_limit"]

    text = f"⚠️ {mention_html(user)} یک اخطار گرفت. ({count}/{limit})"
    await update.effective_message.reply_text(text, parse_mode="HTML")

    if count >= limit:
        db.reset_warns(chat_id, user.id)
        action = settings["warn_action"]
        try:
            if action == "ban":
                await context.bot.ban_chat_member(chat_id, user.id)
                await update.effective_message.reply_text(
                    f"🚫 {mention_html(user)} به دلیل رسیدن به سقف اخطار، بن شد.", parse_mode="HTML")
            elif action == "kick":
                await context.bot.ban_chat_member(chat_id, user.id)
                await context.bot.unban_chat_member(chat_id, user.id)
                await update.effective_message.reply_text(
                    f"👢 {mention_html(user)} به دلیل رسیدن به سقف اخطار، اخراج شد.", parse_mode="HTML")
            else:  # mute پیش‌فرض
                await context.bot.restrict_chat_member(
                    chat_id, user.id, permissions=ChatPermissions(can_send_messages=False))
                await update.effective_message.reply_text(
                    f"🔇 {mention_html(user)} به دلیل رسیدن به سقف اخطار، سکوت شد.", parse_mode="HTML")
        except Exception as e:
            await update.effective_message.reply_text(f"خطا در اعمال مجازات: {e}")


async def cmd_unwarn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await require_admin_and_reply(update, context)
    if not target:
        return
    chat_id = update.effective_chat.id
    user = target.from_user
    db.reset_warns(chat_id, user.id)
    await update.effective_message.reply_text(f"✅ اخطارهای {mention_html(user)} پاک شد.", parse_mode="HTML")


async def cmd_mute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await require_admin_and_reply(update, context)
    if not target:
        return
    if not await is_bot_admin(update, context):
        await update.effective_message.reply_text("⛔️ من باید ادمین گروه باشم.")
        return
    chat_id = update.effective_chat.id
    user = target.from_user

    args_text = " ".join(context.args) if context.args else ""
    duration = parse_duration(args_text)
    until_date = None
    if duration:
        import time
        until_date = int(time.time() + duration.total_seconds())

    try:
        await context.bot.restrict_chat_member(
            chat_id, user.id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=until_date,
        )
        dur_text = f" به مدت {args_text}" if duration else " (نامحدود)"
        await update.effective_message.reply_text(
            f"🔇 {mention_html(user)} سکوت شد{dur_text}.", parse_mode="HTML")
    except Exception as e:
        await update.effective_message.reply_text(f"خطا در اعمال سکوت: {e}")


async def cmd_unmute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await require_admin_and_reply(update, context)
    if not target:
        return
    chat_id = update.effective_chat.id
    user = target.from_user
    try:
        await context.bot.restrict_chat_member(
            chat_id, user.id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_audios=True,
                can_send_documents=True,
                can_send_photos=True,
                can_send_videos=True,
                can_send_video_notes=True,
                can_send_voice_notes=True,
                can_send_polls=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
            ),
        )
        await update.effective_message.reply_text(f"🔊 سکوت {mention_html(user)} برداشته شد.", parse_mode="HTML")
    except Exception as e:
        await update.effective_message.reply_text(f"خطا: {e}")


async def cmd_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await require_admin_and_reply(update, context)
    if not target:
        return
    if not await is_bot_admin(update, context):
        await update.effective_message.reply_text("⛔️ من باید ادمین گروه باشم.")
        return
    chat_id = update.effective_chat.id
    user = target.from_user
    try:
        await context.bot.ban_chat_member(chat_id, user.id)
        await update.effective_message.reply_text(f"🚫 {mention_html(user)} بن شد.", parse_mode="HTML")
    except Exception as e:
        await update.effective_message.reply_text(f"خطا در بن کردن: {e}")


async def cmd_unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await require_admin_and_reply(update, context)
    if not target:
        return
    chat_id = update.effective_chat.id
    user = target.from_user
    try:
        await context.bot.unban_chat_member(chat_id, user.id)
        await update.effective_message.reply_text(f"✅ {mention_html(user)} آنبن شد.", parse_mode="HTML")
    except Exception as e:
        await update.effective_message.reply_text(f"خطا: {e}")


async def cmd_kick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await require_admin_and_reply(update, context)
    if not target:
        return
    if not await is_bot_admin(update, context):
        await update.effective_message.reply_text("⛔️ من باید ادمین گروه باشم.")
        return
    chat_id = update.effective_chat.id
    user = target.from_user
    try:
        await context.bot.ban_chat_member(chat_id, user.id)
        await context.bot.unban_chat_member(chat_id, user.id)  # بن سپس آنبن = اخراج
        await update.effective_message.reply_text(f"👢 {mention_html(user)} از گروه اخراج شد.", parse_mode="HTML")
    except Exception as e:
        await update.effective_message.reply_text(f"خطا در اخراج: {e}")
