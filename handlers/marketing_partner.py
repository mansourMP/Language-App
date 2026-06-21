from telegram import Update
from telegram.ext import CallbackContext
from tinydb import TinyDB, where
from core.marketing import get_marketing_partner
from core.users import get_or_create_user
from keyboards import main_menu_keyboard

users_db = TinyDB("db.json")

PARTNER_BTN = "💼 My Marketing Users"


def handle_marketing_partner(update: Update, context: CallbackContext) -> bool:
    """Show paid users that came via this partner's marketing link."""
    text = (update.message.text or "").strip()
    if text != PARTNER_BTN:
        return False

    user_id = update.effective_user.id
    partner = get_marketing_partner(user_id)
    if not partner or not partner.get("active", True):
        update.message.reply_text("You are not in the marketing partner list.")
        return True

    # Fetch paid users for this partner
    rows = users_db.search(
        (where("is_from_marketing") == True)
        & (where("marketing_partner_id") == user_id)
        & (where("paid_by_partner") == True)
    )

    if not rows:
        update.message.reply_text("No paid users yet from your link.")
        return True

    lines = ["💰 Your paid users:"]
    for u in rows:
        lines.append(f"- user_id: {u.get('user_id')} | plan: {u.get('plan', 'free')}")

    user = get_or_create_user(user_id)
    lang = user.get("language", "en")
    update.message.reply_text("\n".join(lines), reply_markup=main_menu_keyboard(lang, user_id))
    return True
