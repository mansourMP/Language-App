from telegram import Update
from telegram.ext import CallbackContext
from core.users import get_or_create_user


def handle_share_friends(update: Update, context: CallbackContext) -> bool:
    """Send personal referral link to the user."""
    user_id = update.effective_user.id
    get_or_create_user(user_id)  # ensure user exists

    bot_username = context.bot.username or "YourBot"
    ref_link = f"https://t.me/{bot_username}?start=ref_{user_id}"

    msg = (
        "Send this link to your friends:\n"
        f"{ref_link}\n\n"
        "You will earn +5 credits for each friend who joins using your link."
    )

    if update.message:
        update.message.reply_text(msg)
        return True

    if update.callback_query:
        query = update.callback_query
        query.answer()
        query.message.reply_text(msg)
        return True

    return False
