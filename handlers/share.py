from telegram import Update
from telegram.ext import CallbackContext
from keyboards import main_menu_keyboard

def entry_share(update: Update, context: CallbackContext):
    user = update.effective_user
    lang = "en"
    msg = {
        "en": "Share with friends:\nhttps://t.me/your_bot_username\nSend this link to invite others.",
        "uz": "Do‘stlar bilan ulashing:\nhttps://t.me/your_bot_username\nUlarni taklif qilish uchun shu havolani yuboring.",
        "ru": "Поделитесь с друзьями:\nhttps://t.me/your_bot_username\nОтправьте эту ссылку, чтобы пригласить других.",
    }.get(lang, "Share this link:\nhttps://t.me/your_bot_username")
    update.message.reply_text(msg, reply_markup=main_menu_keyboard(lang, user.id))
