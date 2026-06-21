from telegram.ext import (
    Updater,
    CommandHandler,
    MessageHandler,
    Filters,
    CallbackQueryHandler,
    PreCheckoutQueryHandler,
)

from config import TELEGRAM_BOT_TOKEN

# ---------- Admin ----------
from handlers.admin import (
    admin_add_credits,
    admin_set_plan,
    admin_create_partner_link,
    admin_partner_stats,
)

# ---------- Main flows ----------
from handlers.start import start
from handlers.language import handle_language_choice
from handlers.menu import handle_menu
from handlers.shop import entry_shop, handle_shop_choice, handle_shop_callback
from handlers.progress import handle_progress_choice
from handlers.corporation import handle_corporation_choice
from handlers.study import (
    handle_study_menu_choice,
    handle_study_text_if_any,
    handle_study_set_open,
    handle_study_set_delete,
    handle_quiz_start,
    handle_quiz_answer,
    handle_quiz_button,
    handle_review_mistakes,
    handle_post_generation_actions,
)
from handlers.subject_save import handle_subject_name

# ---------- Library ----------
from handlers.library import (
    handle_library_callback,
    handle_new_folder_name,
    handle_library_text,
)
from handlers.admin_panel import (
    handle_admin_entry,
    handle_admin_text,
)
from core.logger import log_message
from handlers.ai_lab import handle_ai_lab_choice, handle_ai_lab_topic, handle_ai_lab_actions
from handlers.progress import handle_progress_choice
from handlers.share_friends import handle_share_friends
from handlers.shop import handle_precheckout, handle_successful_payment

from keyboards import LANG_CHOICES, main_menu_keyboard
from core.users import get_or_create_user


# ---------------------------------------------------
# DEBUG HANDLER FOR PREMIUM EMOJI (TEMPORARY)
# ---------------------------------------------------


def debug_media(update, context):
    msg = update.message
    if not msg:
        return

    # 1) Stickers (including your result “gifs” from RESULT_GIF_POOLS)
    if msg.sticker:
        print("\nSTICKER file_id:", msg.sticker.file_id, "\n")
        msg.reply_text(f"sticker file_id:\n{msg.sticker.file_id}")

    # 2) Real GIFs sent via GIF panel (Telegram treats them as animation)
    if msg.animation:
        print("\nANIMATION file_id:", msg.animation.file_id, "\n")
        msg.reply_text(f"animation file_id:\n{msg.animation.file_id}")


# ---------------------------------------------------
# ROUTER FOR *ALL* TEXT MESSAGES
# ---------------------------------------------------

def _route_text(update, context):
    # always work with Telegram user_id, never raw Update
    user_id = update.effective_user.id
    user = get_or_create_user(user_id)

    lang = user.get("language", "en")
    text = (update.message.text or "").strip()
    log_message(user_id, "user", text)

    # 0) LANGUAGE CHOICE
    if any(text == label for row in LANG_CHOICES for label in row):
        return handle_language_choice(update, context)

    # Subject name capture
    if handle_subject_name(update, context):
        return

    # ADMIN panel stateful handling
    if handle_admin_entry(update, context):
        return
    if handle_admin_text(update, context):
        return

    # 1) LIBRARY: legacy new folder placeholder
    if handle_new_folder_name(update, context):
        return

    # 2) SHOP choices
    if handle_shop_choice(update, context):
        return

    # 3) PROGRESS choices (Back/Menu shortcuts)
    if handle_progress_choice(update, context):
        return

    # 4) LIBRARY text flow
    if handle_library_text(update, context):
        return

    # 4) CORPORATION choices
    if handle_corporation_choice(update, context):
        return

    # 5) AI LAB choices/actions
    if handle_ai_lab_actions(update, context):
        return
    if handle_ai_lab_topic(update, context):
        return
    if handle_ai_lab_choice(update, context):
        return

    # 6) POST-GENERATION actions (Save / Regenerate / Delete)
    if handle_post_generation_actions(update, context):
        return

    # 7) STUDY: DELETE command
    if handle_study_set_delete(update, context):
        return

    # 8) STUDY: OPEN SET command
    if handle_study_set_open(update, context):
        return

    # 9) STUDY: QUIZ START ("QUIZ <id>")
    if handle_quiz_start(update, context):
        return

    # 10) STUDY: typed quiz answers
    if handle_quiz_answer(update, context):
        return

    # 11) STUDY: menu buttons (Paste / Generate / Back)
    if handle_study_menu_choice(update, context):
        return

    # 12) STUDY: pasted text (after 📝 Paste Text)
    if handle_study_text_if_any(update, context):
        return

    # 13) MAIN MENU (fallback)
    return handle_menu(update, context)



# ---------------------------------------------------
# MAIN ENTRY POINT
# ---------------------------------------------------
def main():
    print("Initializing bot...")

    updater = Updater(TELEGRAM_BOT_TOKEN, use_context=True)
    dp = updater.dispatcher

    # ---------- COMMANDS ----------
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("add_credits", admin_add_credits))
    dp.add_handler(CommandHandler("set_plan", admin_set_plan))
    dp.add_handler(CommandHandler("partner_link", admin_create_partner_link))
    dp.add_handler(CommandHandler("partner_stats", admin_partner_stats))

    # ---------- CALLBACKS (inline buttons) ----------
    # Quiz: review mistakes
    dp.add_handler(
        CallbackQueryHandler(handle_review_mistakes, pattern="^review_mistakes$")
    )

    # Quiz: inline answer/nav/finish/menu
    dp.add_handler(
        CallbackQueryHandler(
            handle_quiz_button,
            pattern="^(ans:|nav:|finish:|menu)",
        )
    )

    # Payments: Telegram Stars pre-checkout
    dp.add_handler(PreCheckoutQueryHandler(handle_precheckout))
    dp.add_handler(MessageHandler(Filters.successful_payment, handle_successful_payment))

    # Shop: manual pay button
    dp.add_handler(CallbackQueryHandler(handle_shop_callback, pattern="^shop_pay$"))
    dp.add_handler(CallbackQueryHandler(handle_shop_callback, pattern="^shop_stars$"))
    dp.add_handler(CallbackQueryHandler(handle_shop_callback, pattern="^stars_pack:"))

    # Library navigation (open folder, new folder from menu, back to library/main)
    dp.add_handler(
        CallbackQueryHandler(
            handle_library_callback,
            pattern="^(lib_open:|lib_back|lib_delete:|lib_practice:|lib_menu)",
        )
    )

    # ---------- TEXT ROUTER ----------
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, _route_text))

    # ---------- MEDIA DEBUG (TEMPORARY) ----------
    dp.add_handler(MessageHandler(Filters.all, debug_media))
   

    # ---------- START BOT ----------
    updater.start_polling()
    print("Bot started. Press Ctrl+C to stop.")
    updater.idle()


if __name__ == "__main__":
    main()
