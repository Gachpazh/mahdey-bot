"""
ماژول دیتابیس ربات مدیریت گروه
از SQLite برای ذخیره‌سازی تنظیمات گروه، اخطارها و آمار فعالیت کاربران استفاده می‌کند.
"""
import sqlite3
import threading
from contextlib import contextmanager

DB_PATH = "bot_data.db"
_lock = threading.Lock()


def init_db():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS groups (
                chat_id INTEGER PRIMARY KEY,
                title TEXT,
                welcome_enabled INTEGER DEFAULT 1,
                welcome_text TEXT DEFAULT 'کاربر گرامی {name} به گروه {group} خوش آمدید! 🌹',
                warn_limit INTEGER DEFAULT 3,
                warn_action TEXT DEFAULT 'mute',
                antispam_enabled INTEGER DEFAULT 0,
                link_filter_enabled INTEGER DEFAULT 0
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS warns (
                chat_id INTEGER,
                user_id INTEGER,
                count INTEGER DEFAULT 0,
                PRIMARY KEY (chat_id, user_id)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS activity (
                chat_id INTEGER,
                user_id INTEGER,
                full_name TEXT,
                username TEXT,
                message_count INTEGER DEFAULT 0,
                PRIMARY KEY (chat_id, user_id)
            )
        """)
        conn.commit()


@contextmanager
def get_conn():
    with _lock:
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()


# ---------- تنظیمات گروه ----------

def ensure_group(chat_id: int, title: str = ""):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM groups WHERE chat_id=?", (chat_id,))
        if not cur.fetchone():
            cur.execute("INSERT INTO groups (chat_id, title) VALUES (?, ?)", (chat_id, title))
            conn.commit()
        else:
            cur.execute("UPDATE groups SET title=? WHERE chat_id=?", (title, chat_id))
            conn.commit()


def get_group_settings(chat_id: int) -> sqlite3.Row:
    ensure_group(chat_id)
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM groups WHERE chat_id=?", (chat_id,))
        return cur.fetchone()


def update_group_setting(chat_id: int, field: str, value):
    allowed = {"welcome_enabled", "welcome_text", "warn_limit", "warn_action",
               "antispam_enabled", "link_filter_enabled", "title"}
    if field not in allowed:
        raise ValueError("فیلد غیرمجاز")
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(f"UPDATE groups SET {field}=? WHERE chat_id=?", (value, chat_id))
        conn.commit()


def toggle_group_setting(chat_id: int, field: str) -> int:
    """مقدار بولی (0/1) را معکوس می‌کند و مقدار جدید را برمی‌گرداند."""
    settings = get_group_settings(chat_id)
    new_val = 0 if settings[field] else 1
    update_group_setting(chat_id, field, new_val)
    return new_val


# ---------- اخطارها ----------

def add_warn(chat_id: int, user_id: int) -> int:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT count FROM warns WHERE chat_id=? AND user_id=?", (chat_id, user_id))
        row = cur.fetchone()
        if row:
            new_count = row["count"] + 1
            cur.execute("UPDATE warns SET count=? WHERE chat_id=? AND user_id=?",
                        (new_count, chat_id, user_id))
        else:
            new_count = 1
            cur.execute("INSERT INTO warns (chat_id, user_id, count) VALUES (?, ?, ?)",
                        (chat_id, user_id, new_count))
        conn.commit()
        return new_count


def reset_warns(chat_id: int, user_id: int):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM warns WHERE chat_id=? AND user_id=?", (chat_id, user_id))
        conn.commit()


def get_warns(chat_id: int, user_id: int) -> int:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT count FROM warns WHERE chat_id=? AND user_id=?", (chat_id, user_id))
        row = cur.fetchone()
        return row["count"] if row else 0


# ---------- آمار فعالیت / رنکینگ ----------

def bump_activity(chat_id: int, user_id: int, full_name: str, username: str):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT message_count FROM activity WHERE chat_id=? AND user_id=?",
                    (chat_id, user_id))
        row = cur.fetchone()
        if row:
            cur.execute("""UPDATE activity SET message_count=message_count+1,
                           full_name=?, username=? WHERE chat_id=? AND user_id=?""",
                        (full_name, username, chat_id, user_id))
        else:
            cur.execute("""INSERT INTO activity (chat_id, user_id, full_name, username, message_count)
                           VALUES (?, ?, ?, ?, 1)""", (chat_id, user_id, full_name, username))
        conn.commit()


def get_top_users(chat_id: int, limit: int = 10):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""SELECT user_id, full_name, username, message_count FROM activity
                       WHERE chat_id=? ORDER BY message_count DESC LIMIT ?""", (chat_id, limit))
        return cur.fetchall()


def get_user_rank(chat_id: int, user_id: int):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""SELECT user_id, message_count FROM activity
                       WHERE chat_id=? ORDER BY message_count DESC""", (chat_id,))
        rows = cur.fetchall()
        for idx, row in enumerate(rows, start=1):
            if row["user_id"] == user_id:
                return idx, row["message_count"], len(rows)
        return None, 0, len(rows)
