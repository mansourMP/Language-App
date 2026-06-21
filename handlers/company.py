from telegram import Update
from telegram.ext import CallbackContext
from keyboards import main_menu_keyboard

def entry_company(update: Update, context: CallbackContext):
    user = update.effective_user
    lang = "en"
    msg = {
        "en": "🏢 About the company:\nUniversal Study Bot helps you create study sets with AI.\nMore info coming soon.",
        "uz": "🏢 Kompaniya haqida:\nUniversal Study Bot AI yordamida o‘quv to‘plamlar yaratadi.\nKo‘proq ma’lumot tez orada.",
        "ru": "🏢 О компании:\nUniversal Study Bot создаёт учебные наборы с помощью AI.\nБольше информации скоро.",
    }.get(lang, "About the company coming soon.")
    update.message.reply_text(msg, reply_markup=main_menu_keyboard(lang, user.id))
