import re
from datetime import timedelta

from telegram import Chat, ChatMember, Update
from telegram.ext import ContextTypes

DURATION_RE = re.compile(r"^(\d+)\s*(m|min|h|hour|d|day|w|week)?$", re.IGNORECASE)

UNIT_MAP = {
    "m": "minutes", "min": "minutes",
    "h": "hours", "hour": "hours",
    "d": "days", "day": "days",
    "w": "weeks", "week": "weeks",
    None: "minutes",
}


def parse_duration(text: str):
    """متن‌هایی مثل '10m', '2h', '1d' را به timedelta تبدیل می‌کند. در صورت خطا None برمی‌گرداند."""
    if not text:
        return None
    text = text.strip()
    match = DURATION_RE.match(text)
    if not match:
        return None
    amount = int(match.group(1))
    unit = match.group(2)
    unit = unit.lower() if unit else None
    kwarg = UNIT_MAP.get(unit, "minutes")
    return timedelta(**{kwarg: amount})


async def is_user_admin(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int = None) -> bool:
    """بررسی می‌کند آیا کاربر (پیش‌فرض: فرستنده پیام) ادمین گروه است یا خیر."""
    chat = update.effective_chat
    if chat.type == Chat.PRIVATE:
        return True  # در چت خصوصی محدودیتی اعمال نمی‌شود
    uid = user_id or update.effective_user.id
    try:
        member = await context.bot.get_chat_member(chat.id, uid)
        return member.status in (ChatMember.ADMINISTRATOR, ChatMember.OWNER)
    except Exception:
        return False


async def is_bot_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    chat = update.effective_chat
    try:
        member = await context.bot.get_chat_member(chat.id, context.bot.id)
        return member.status in (ChatMember.ADMINISTRATOR, ChatMember.OWNER)
    except Exception:
        return False


def display_name(user) -> str:
    if user.username:
        return f"@{user.username}"
    return user.full_name or str(user.id)


def mention_html(user) -> str:
    name = user.full_name or (f"@{user.username}" if user.username else str(user.id))
    return f'<a href="tg://user?id={user.id}">{name}</a>'
