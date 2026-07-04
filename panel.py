from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

import database as db
from helpers import is_user_admin

WARN_ACTIONS = ["mute", "kick", "ban"]
WARN_ACTION_LABELS = {"mute": "سکوت", "kick": "اخراج", "ban": "بن"}


def build_panel_markup(chat_id: int) -> InlineKeyboardMarkup:
    s = db.get_group_settings(chat_id)
    welcome_state = "✅ روشن" if s["welcome_enabled"] else "❌ خاموش"
    antispam_state = "✅ روشن" if s["antispam_enabled"] else "❌ خاموش"
    linkfilter_state = "✅ روشن" if s["link_filter_enabled"] else "❌ خاموش"
    warn_action_label = WARN_ACTION_LABELS.get(s["warn_action"], s["warn_action"])

    keyboard = [
        [InlineKeyboardButton(f"👋 پیام خوش‌آمد: {welcome_state}", callback_data="panel:toggle:welcome_enabled")],
        [InlineKeyboardButton(f"🚫 ضد اسپم: {antispam_state}", callback_data="panel:toggle:antispam_enabled")],
        [InlineKeyboardButton(f"🔗 فیلتر لینک: {linkfilter_state}", callback_data="panel:toggle:link_filter_enabled")],
        [
            InlineKeyboardButton("➖", callback_data="panel:warnlimit:dec"),
            InlineKeyboardButton(f"سقف اخطار: {s['warn_limit']}", callback_data="panel:noop"),
            InlineKeyboardButton("➕", callback_data="panel:warnlimit:inc"),
        ],
        [InlineKeyboardButton(f"⚖️ مجازات اخطار: {warn_action_label} (تغییر)", callback_data="panel:warnaction:cycle")],
        [InlineKeyboardButton("🔄 بروزرسانی", callback_data="panel:refresh"),
         InlineKeyboardButton("❌ بستن", callback_data="panel:close")],
    ]
    return InlineKeyboardMarkup(keyboard)


async def cmd_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat.type == "private":
        await update.effective_message.reply_text("این پنل فقط در گروه‌ها قابل استفاده است.")
        return
    if not await is_user_admin(update, context):
        await update.effective_message.reply_text("⛔️ فقط ادمین‌های گروه به پنل مدیریت دسترسی دارند.")
        return

    db.ensure_group(chat.id, chat.title or "")
    await update.effective_message.reply_text(
        "⚙️ <b>پنل مدیریت گروه</b>\nبرای تغییر هر گزینه روی آن ضربه بزنید:",
        reply_markup=build_panel_markup(chat.id),
        parse_mode="HTML",
    )


async def panel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    chat = update.effective_chat

    if not await is_user_admin(update, context, user_id=query.from_user.id):
        await query.answer("⛔️ فقط ادمین‌ها می‌توانند تنظیمات را تغییر دهند.", show_alert=True)
        return

    data = query.data.split(":")  # panel:action:param
    _, action, *param = data
    param = param[0] if param else None

    if action == "toggle":
        db.toggle_group_setting(chat.id, param)
    elif action == "warnlimit":
        s = db.get_group_settings(chat.id)
        new_limit = s["warn_limit"] + (1 if param == "inc" else -1)
        new_limit = max(1, min(new_limit, 20))
        db.update_group_setting(chat.id, "warn_limit", new_limit)
    elif action == "warnaction":
        s = db.get_group_settings(chat.id)
        current = WARN_ACTIONS.index(s["warn_action"]) if s["warn_action"] in WARN_ACTIONS else 0
        new_action = WARN_ACTIONS[(current + 1) % len(WARN_ACTIONS)]
        db.update_group_setting(chat.id, "warn_action", new_action)
    elif action == "close":
        await query.message.delete()
        await query.answer()
        return
    elif action == "refresh":
        pass
    elif action == "noop":
        await query.answer()
        return

    await query.edit_message_reply_markup(reply_markup=build_panel_markup(chat.id))
    await query.answer("✅ اعمال شد")
