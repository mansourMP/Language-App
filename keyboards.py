from telegram import ReplyKeyboardMarkup
from config import ADMIN_IDS
from tinydb import TinyDB, where
from core.marketing import marketing_db

partners_db = TinyDB("partners.json")

# ==============
#  LANGUAGE PICK
# ==============

LANG_CHOICES = [
    ["🇺🇿 O‘zbek", "🇬🇧 English", "🇷🇺 Русский"]
]


def language_keyboard():
    return ReplyKeyboardMarkup(
        LANG_CHOICES,
        resize_keyboard=True,
        one_time_keyboard=True,
    )


# ==========================
#  MAIN MENU – LABELS BY LANG
# ==========================

MAIN_MENU_LABELS = {
    "en": {
        "study_my_material": "📚 Study from My Material",
        "ai_lab": "🤖 AI Study Lab",
        "shop": "🛒 Shop",
        "progress": "📊 My Progress",
        "library": "📁 My Library",
        "profile": "👤 Profile",
        "share": "🤝 Share with Friends",
        "company": "🏢 Company",
    },
    "uz": {
        "study_my_material": "📚 Mening Materialimdan O‘qish",
        "ai_lab": "🤖 AI O‘quv Laboratoriyasi",
        "shop": "🛒 Do‘kon",
        "progress": "📊 Mening Natijalarim",
        "library": "📁 Mening Kutubxonam",
        "profile": "⚙️ Profil / Sozlamalar",
        "share": "🔗 Do‘stlarga ulashish",
        "company": "🏢 Kompaniya",
    },
    "ru": {
        "study_my_material": "📚 Учиться по моим материалам",
        "ai_lab": "🤖 AI Лаборатория",
        "shop": "🛒 Магазин",
        "progress": "📊 Мой прогресс",
        "library": "📁 Моя библиотека",
        "profile": "⚙️ Профиль / Настройки",
        "share": "🔗 Поделиться с друзьями",
        "company": "🏢 О компании",
    },
}


def main_menu_keyboard(lang: str, user_id: int = None):
    t = MAIN_MENU_LABELS.get(lang, MAIN_MENU_LABELS["en"])
    keyboard = [
        [t["study_my_material"], t["ai_lab"]],
        [t["shop"], t["progress"]],
        [t["library"], t["profile"]],
        [t["share"], t["company"]],
    ]
    if user_id in ADMIN_IDS:
        keyboard.append(["🛠 ADMIN PANEL"])
    if user_id and partners_db.search(where("user_id") == user_id):
        keyboard.append(["🤝 Corporation"])
    if user_id and marketing_db.search(where("partner_id") == user_id):
        keyboard.append(["💼 My Marketing Users"])
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
