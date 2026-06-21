from telegram import Update
from telegram.ext import CallbackContext
from core.users import get_or_create_user, save_user
from core.marketing import get_marketing_partner
from keyboards import language_keyboard


def start(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    user = get_or_create_user(user_id)

    # Parse payload from /start arguments (supports "/start ref_123" or "/start mk_999")
    text = (update.message.text or "").strip()
    parts = text.split()
    payload = parts[1] if len(parts) > 1 else (context.args[0] if context.args else None)
    payload = (payload or "").strip()

    # ----- User referral: /start ref_<user_id> -----
    if payload.startswith("ref_"):
        try:
            referrer_id = int(payload.replace("ref_", "", 1))
        except ValueError:
            referrer_id = None

        if referrer_id and referrer_id != user_id and not user.get("ref_by_user"):
            referrer = get_or_create_user(referrer_id)
            # Reward referrer
            referrer["credits"] = referrer.get("credits", 0) + 5
            referrals = referrer.get("referrals") or []
            if user_id not in referrals:
                referrals.append(user_id)
            referrer["referrals"] = referrals
            save_user(referrer)

            # Reward new user
            user["credits"] = user.get("credits", 0) + 5
            user["ref_by_user"] = referrer_id
            save_user(user)

            # Notify referrer
            try:
                context.bot.send_message(
                    chat_id=referrer_id,
                    text="🔥 New user joined via your link. You earned +5 credits!",
                )
            except Exception:
                pass

            # Welcome bonus message
            update.message.reply_text("You joined via a referral and received +5 bonus credits.")

    # ----- Marketing partner: /start mk_<partner_id> -----
    if payload.startswith("mk_"):
        try:
            partner_id = int(payload.replace("mk_", "", 1))
        except ValueError:
            partner_id = None
        if partner_id:
            partner = get_marketing_partner(partner_id)
            if partner:
                user["is_from_marketing"] = True
                user["marketing_partner_id"] = partner_id
                save_user(user)

    text = (
        "Choose your language:\n"
        "Tilni tanlang:\n"
        "Выберите язык:"
    )
    update.message.reply_text(text, reply_markup=language_keyboard())
