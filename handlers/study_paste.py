from telegram import Update
from telegram.ext import CallbackContext, ConversationHandler
from core.users import get_or_create_user

PASTE_AWAITING = 1001

def paste_entry(update: Update, context: CallbackContext):
    user = get_or_create_user(update.effective_user.id)
    lang = user["language"]

    msg = {
        "en": "📝 Send your text (up to 2000 words):",
        "uz": "📝 Matn yuboring (2000 so‘zgacha):",
        "ru": "📝 Отправьте текст (до 2000 слов):",
    }.get(lang)

    update.callback_query.message.reply_text(msg)
    return PASTE_AWAITING


def paste_received(update: Update, context: CallbackContext):
    text = update.message.text

    # Save temporarily
    context.user_data["smm_raw_text"] = text

    # Next step: classify subject
    from handlers.subject_detect import detect_subject
    return detect_subject(update, context)
