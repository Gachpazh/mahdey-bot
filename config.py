import os

# توکن ربات را از متغیر محیطی می‌خواند (روش امن‌تر نسبت به قرار دادن مستقیم در کد)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

if not BOT_TOKEN:
    raise RuntimeError(
        "توکن ربات پیدا نشد! متغیر محیطی BOT_TOKEN را تنظیم کنید.\n"
        "مثال لینوکس/مک: export BOT_TOKEN='123456:ABC-your-token'\n"
        "مثال ویندوز (PowerShell): $env:BOT_TOKEN='123456:ABC-your-token'\n"
        "یا یک فایل .env بسازید (به README.md مراجعه کنید)."
    )
