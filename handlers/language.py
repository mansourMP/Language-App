from telegram import Update
from telegram.ext import CallbackContext
from core.users import get_or_create_user, update_user
from keyboards import main_menu_keyboard

def handle_language_choice(update: Update, context: CallbackContext):
    text = update.message.text
    lang = "en"
    if "O‘zbek" in text:
        lang = "uz"
    elif "Русский" in text:
        lang = "ru"

    user_id = update.effective_user.id
    get_or_create_user(user_id)
    update_user(user_id, language=lang)

    if lang == "en":
        msg = "Language set to English. Welcome to Universal Study Engine."
    elif lang == "uz":
        msg = "Til o‘zbek tiliga o‘zgartirildi. Universal Study Engine ga xush kelibsiz."
    else:
        msg = "Язык изменён на русский. Добро пожаловать в Universal Study Engine."

    update.message.reply_text(msg, reply_markup=main_menu_keyboard(lang, user_id))
