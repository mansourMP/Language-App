from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import CallbackContext
from tinydb import TinyDB, where
from core.users import get_or_create_user
from keyboards import main_menu_keyboard

partners_db = TinyDB("partners.json")
users_db = TinyDB("db.json")

BTN_STATS = "👀 My Stats"
BTN_REF_LINK = "🔗 My Referral Link"
BTN_BACK = "⬅️ Back to Menu"


def _corp_keyboard():
    return ReplyKeyboardMarkup(
        [
            [BTN_STATS],
            [BTN_REF_LINK],
            [BTN_BACK],
        ],
        resize_keyboard=True,
    )


def entry_corporation(update: Update, context: CallbackContext):
    user = update.effective_user
    lang = "en"
    update.message.reply_text(
        {
            "en": "🤝 Partner Hub\nChoose an option:",
            "uz": "🤝 Hamkor markazi\nTanlang:",
            "ru": "🤝 Центр партнёров\nВыберите:",
        }.get(lang),
        reply_markup=_corp_keyboard(),
    )


def handle_corporation_choice(update: Update, context: CallbackContext) -> bool:
    text = (update.message.text or "").strip()
    user_id = update.effective_user.id
    user = get_or_create_user(user_id)
    lang = user.get("language", "en")

    if text == BTN_BACK:
        update.message.reply_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, user_id),
        )
        return True

    partner = partners_db.search(where("user_id") == user_id)
    if not partner:
        return False  # not a partner
    partner = partner[0]

    if text == BTN_REF_LINK:
        ref_code = partner.get("ref_code", "REFCODE")
        bot_link = f"t.me/YourBot?start=ref_{ref_code}"
        update.message.reply_text(
            f"Share this link in your channel/DMs:\n{bot_link}",
            reply_markup=_corp_keyboard(),
        )
        return True

    if text == BTN_STATS:
        stats_text = _build_partner_stats(user_id)
        update.message.reply_text(stats_text, reply_markup=_corp_keyboard())
        return True

    return False


def _build_partner_stats(partner_id: int) -> str:
    rows = users_db.search(where("referred_by") == partner_id)
    smart = len([r for r in rows if r.get("plan") == "basic"])
    genius = len([r for r in rows if r.get("plan") == "pro"])
    paid_smart = smart
    paid_genius = genius
    # Last 30 days
    cutoff = datetime.utcnow() - timedelta(days=30)
    partner = partners_db.search(where("user_id") == partner_id)
    sales_history = partner[0].get("sales_history", []) if partner else []
    smart_30 = len([s for s in sales_history if s.get("plan") == "basic" and s.get("timestamp", "") >= cutoff.isoformat()])
    genius_30 = len([s for s in sales_history if s.get("plan") == "pro" and s.get("timestamp", "") >= cutoff.isoformat()])
    return (
        "You brought:\n\n"
        f"{paid_smart} paid Smart\n"
        f"{paid_genius} paid Genius\n\n"
        f"Last 30 days: {smart_30} Smart, {genius_30} Genius\n\n"
        f"Smart: {smart}\n"
        f"Genius: {genius}"
    )
from datetime import datetime, timedelta
