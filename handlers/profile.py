from telegram import Update
from telegram.ext import CallbackContext

from core.users import get_or_create_user
from keyboards import main_menu_keyboard, language_keyboard

def entry_profile(update: Update, context: CallbackContext):
    user = get_or_create_user(update.effective_user.id)
    lang = user["language"]

    msg = {
        "en": "👤 Profile\nChoose your language:",
        "uz": "👤 Profil\nTilni tanlang:",
        "ru": "👤 Профиль\nВыберите язык:",
    }.get(lang, "👤 Profile\nChoose your language:")

    update.message.reply_text(msg, reply_markup=language_keyboard())
