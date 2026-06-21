# ============================================
# handlers/study_my_material.py
# Final full version (compatible with your router & study.py)
# ============================================

from telegram import Update
from telegram.ext import CallbackContext

from core.users import get_or_create_user
from keyboards import main_menu_keyboard
from handlers.study import study_entry_keyboard  # <-- add this import

def entry_study_my_material(update: Update, context: CallbackContext):
    """
    Entry point for 📚 Study from My Material (Main Menu).

    Now it shows:
    - 📝 Paste Text (Start Now)
    """
    user = get_or_create_user(update.effective_user.id)
    lang = user.get("language", "en")

    # reset any pending study state
    for key in ["awaiting_difficulty", "pending_set_id", "save_pending_set_id",
                "awaiting_new_folder_for_save", "awaiting_study_text"]:
        context.user_data.pop(key, None)

    msg = {
        "en": "Paste your text to start studying.",
        "uz": "O‘qishni boshlash uchun matningizni joylashtiring.",
        "ru": "Вставьте текст, чтобы начать обучение.",
    }.get(lang)

    update.message.reply_text(msg, reply_markup=study_entry_keyboard(lang))
    return True




def handle_pasted_text(update: Update, context: CallbackContext):
    """
    THIS FUNCTION IS NOT USED DIRECTLY ANYMORE.
    DO NOT DELETE IT, because your architecture may import it.
    Study-from-my-material uses the logic inside handlers.study.
    """
    user = get_or_create_user(update.effective_user.id)
    lang = user["language"]

    raw_text = (update.message.text or "").strip()
    if not raw_text:
        update.message.reply_text(
            {
                "en": "Text is empty. Please send normal text.",
                "uz": "Matn bo‘sh. Iltimos, matn yuboring.",
                "ru": "Текст пустой. Отправьте обычный текст.",
            }.get(lang, "Text is empty.")
        )
        return True

    # FALLBACK ONLY — normally study.py handles everything.
    update.message.reply_text(
        {
            "en": "Got your text. Processing in Study Mode...",
            "uz": "Matn qabul qilindi. O‘qish rejimida qayta ishlanmoqda...",
            "ru": "Текст получен. Обрабатываем в режиме обучения...",
        }.get(lang)
    )
    update.message.reply_text(
        "If nothing happens, your router MUST call handle_study_text_if_any."
    )
    return True
