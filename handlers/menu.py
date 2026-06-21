from telegram import Update
from telegram.ext import CallbackContext

from core.users import get_or_create_user
from keyboards import MAIN_MENU_LABELS, main_menu_keyboard

from handlers.study_my_material import entry_study_my_material
from handlers.ai_lab import entry_ai_lab
from handlers.shop import entry_shop
from handlers.progress import entry_progress
from handlers.library import entry_library
from handlers.profile import entry_profile
from handlers.corporation import entry_corporation
from handlers.share import entry_share
from handlers.company import entry_company
from handlers.share_friends import handle_share_friends
from handlers.marketing_partner import handle_marketing_partner, PARTNER_BTN


def handle_menu(update: Update, context: CallbackContext):
    """
    Routes main-menu button presses based on the user's language.
    Called as a fallback from _route_text in bot.py.
    """
    user = get_or_create_user(update.effective_user.id)
    lang = user["language"]
    text = (update.message.text or "").strip()

    labels = MAIN_MENU_LABELS.get(lang, MAIN_MENU_LABELS["en"])

    # 📚 Study from My Material
    if text == labels["study_my_material"]:
        return entry_study_my_material(update, context)

    # 🤖 AI Study Lab
    if text == labels["ai_lab"]:
        return entry_ai_lab(update, context)

    # 🛒 Resource Shop
    if text == labels["shop"]:
        return entry_shop(update, context)

    # 📊 My Progress
    if text == labels["progress"]:
        return entry_progress(update, context)

    # 📁 My Library
    if text == labels["library"]:
        return entry_library(update, context)

    # ⚙️ Profile / Settings
    if text == labels["profile"]:
        return entry_profile(update, context)

    if text == labels["share"]:
        # Share with friends (referral link)
        return handle_share_friends(update, context)

    if text == labels["company"]:
        return entry_company(update, context)

    if text == "🤝 Corporation":
        return entry_corporation(update, context)

    if text == PARTNER_BTN:
        return handle_marketing_partner(update, context)

    # Fallback – re-show main menu if nothing matched
    update.message.reply_text(
        {
            "en": "Choose an option:",
            "uz": "Bo‘limlardan birini tanlang:",
            "ru": "Выберите действие:",
        }.get(lang, "Choose an option:"),
        reply_markup=main_menu_keyboard(lang, user["user_id"]),
    )
