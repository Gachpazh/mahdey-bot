"""
ربات مدیریت گروه Mahdey
=========================
اجرا:
    python bot.py

پیش‌نیاز: متغیر محیطی BOT_TOKEN باید تنظیم شده باشد (به README.md مراجعه کنید).
"""
import logging

from telegram import Update, BotCommand
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

import database as db
from config import BOT_TOKEN
import admin_actions as admin
import ranking
import panel
from welcome import welcome_new_member

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("MahdeyBot")

# کلمات فارسی که با ریپلای روی یک پیام، اکشن مربوطه را فعال می‌کنند
TEXT_TRIGGERS = {
    "پین": admin.cmd_pin,
    "آنپین": admin.cmd_unpin,
    "حذف": admin.cmd_delete,
    "اخطار": admin.cmd_warn,
    "حذف اخطار": admin.cmd_unwarn,
    "آزاد": admin.cmd_unmute,
    "بن": admin.cmd_ban,
    "آنبن": admin.cmd_unban,
    "اخراج": admin.cmd_kick,
}


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "سلام 👋 من ربات مدیریت گروه Mahdey هستم.\n"
        "من رو به گروهت اضافه کن و ادمینم کن تا بتونم کمکت کنم گروه رو مدیریت کنی.\n"
        "برای دیدن لیست کامل قابلیت‌ها /help رو بفرست."
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📖 <b>راهنمای ربات Mahdey</b>\n\n"
        "<b>روش استفاده:</b> روی پیام موردنظر ریپلای کن و یکی از کلمات زیر رو بفرست:\n\n"
        "📌 <code>پین</code> — پین کردن پیام\n"
        "📌 <code>آنپین</code> — برداشتن پین\n"
        "🗑 <code>حذف</code> — حذف پیام\n"
        "⚠️ <code>اخطار</code> — یک اخطار به کاربر بده\n"
        "✅ <code>حذف اخطار</code> — پاک کردن اخطارهای کاربر\n"
        "🔇 <code>/mute [مدت]</code> — سکوت کاربر (مثال: /mute 10m یا /mute 2h)\n"
        "🔊 <code>آزاد</code> — برداشتن سکوت\n"
        "🚫 <code>بن</code> — بن کردن کاربر\n"
        "✅ <code>آنبن</code> — آنبن کردن کاربر\n"
        "👢 <code>اخراج</code> — اخراج کاربر از گروه\n\n"
        "<b>رتبه‌بندی:</b>\n"
        "🏆 /ranking یا «رنکینگ» — نمایش فعال‌ترین اعضا\n"
        "📊 /myrank یا «رتبه من» — رتبه فعلی خودت\n\n"
        "<b>مدیریت:</b>\n"
        "⚙️ /panel — باز کردن پنل تنظیمات گروه (فقط ادمین‌ها)\n\n"
        "⚠️ توجه: تمام دستورات مدیریتی فقط برای ادمین‌های گروه فعال است، "
        "و ربات هم باید ادمین گروه باشد."
    )
    await update.effective_message.reply_text(text, parse_mode="HTML")


async def cmd_ranking_alias(update, context):
    await ranking.cmd_ranking(update, context)


async def cmd_myrank_alias(update, context):
    await ranking.cmd_myrank(update, context)


async def text_dispatcher(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """پیام‌های متنی گروه را بررسی می‌کند: هم برای شمارش فعالیت، هم برای کلمات کلیدی مدیریتی."""
    message = update.effective_message
    if not message or not message.text:
        return

    # همیشه فعالیت را ثبت کن (برای رنکینگ)
    await ranking.track_activity(update, context)

    text_clean = message.text.strip()

    if text_clean in ("رنکینگ", "رتبه‌بندی", "رتبه بندی"):
        await ranking.cmd_ranking(update, context)
        return
    if text_clean == "رتبه من":
        await ranking.cmd_myrank(update, context)
        return

    handler = TEXT_TRIGGERS.get(text_clean)
    if handler:
        await handler(update, context)


async def on_startup(app: Application):
    await app.bot.set_my_commands([
        BotCommand("start", "شروع کار با ربات"),
        BotCommand("help", "راهنمای کامل دستورات"),
        BotCommand("panel", "پنل تنظیمات گروه (ادمین)"),
        BotCommand("ranking", "رتبه‌بندی فعال‌ترین اعضا"),
        BotCommand("myrank", "رتبه فعالیت من"),
        BotCommand("mute", "سکوت کاربر (ریپلای + مدت اختیاری)"),
    ])
    logger.info("ربات Mahdey با موفقیت روشن شد ✅")


def main():
    db.init_db()

    app = ApplicationBuilder().token(BOT_TOKEN).post_init(on_startup).build()

    # دستورات پایه
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))

    # پنل مدیریت
    app.add_handler(CommandHandler("panel", panel.cmd_panel))
    app.add_handler(CallbackQueryHandler(panel.panel_callback, pattern=r"^panel:"))

    # رنکینگ (هم به صورت دستور و هم کلمه فارسی)
    app.add_handler(CommandHandler("ranking", cmd_ranking_alias))
    app.add_handler(CommandHandler("myrank", cmd_myrank_alias))

    # اکشن‌هایی که فقط با دستور اسلش کار می‌کنند (چون نیاز به آرگومان دارند)
    app.add_handler(CommandHandler("mute", admin.cmd_mute))

    # عضو جدید
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome_new_member))

    # دیسپچر کلمات فارسی + ثبت فعالیت (باید بعد از هندلرهای بالا باشد)
    app.add_handler(MessageHandler(
        filters.TEXT & filters.ChatType.GROUPS & ~filters.COMMAND,
        text_dispatcher,
    ))

    logger.info("در حال اجرای ربات با روش polling ...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
