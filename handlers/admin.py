# handlers/admin.py

from telegram import Update
from telegram.ext import CallbackContext

from config import ADMIN_TELEGRAM_ID, PLANS
from core.users import get_or_create_user, save_user
from core.partners import create_partner, compute_partner_stats, get_partner


def _is_admin(update: Update) -> bool:
    """Check if the command sender is the admin."""
    return update.effective_user.id == ADMIN_TELEGRAM_ID


def admin_add_credits(update: Update, context: CallbackContext):
    """
    /add_credits <user_id> <amount> [reason...]

    Example:
    /add_credits 123456789 200 Payment for 200 credits (Nov 22)
    """
    if not _is_admin(update):
        update.message.reply_text("You are not allowed to use this command.")
        return

    args = context.args
    if len(args) < 2:
        update.message.reply_text("Usage: /add_credits <user_id> <amount> [reason]")
        return

    try:
        target_user_id = int(args[0])
        amount = int(args[1])
    except ValueError:
        update.message.reply_text("user_id and amount must be integers.")
        return

    reason = " ".join(args[2:]) if len(args) > 2 else "(no reason provided)"

    user = get_or_create_user(target_user_id)
    old_credits = user.get("credits", 0)
    new_credits = old_credits + amount
    user["credits"] = new_credits
    save_user(user)

    update.message.reply_text(
        f"✅ Added {amount} credits to user {target_user_id}.\n"
        f"Old credits: {old_credits}\nNew credits: {new_credits}\nReason: {reason}"
    )


def admin_set_plan(update: Update, context: CallbackContext):
    """
    /set_plan <user_id> <plan_key>

    plan_key ∈ {free, basic, pro}

    Example:
    /set_plan 123456789 basic
    """
    if not _is_admin(update):
        update.message.reply_text("You are not allowed to use this command.")
        return

    args = context.args
    if len(args) < 2:
        update.message.reply_text("Usage: /set_plan <user_id> <free|basic|pro>")
        return

    try:
        target_user_id = int(args[0])
    except ValueError:
        update.message.reply_text("user_id must be an integer.")
        return

    plan_key = args[1].lower()
    if plan_key not in PLANS:
        update.message.reply_text(
            f"Unknown plan '{plan_key}'. Use one of: {', '.join(PLANS.keys())}."
        )
        return

    user = get_or_create_user(target_user_id)
    old_plan = user.get("plan", "free")
    user["plan"] = plan_key
    user["is_paying"] = plan_key != "free"
    if user.get("is_from_marketing"):
        user["paid_by_partner"] = True
    save_user(user)

    update.message.reply_text(
        f"✅ Changed plan for user {target_user_id}.\n"
        f"{old_plan} → {plan_key}"
    )


def admin_create_partner_link(update: Update, context: CallbackContext):
    """
    /partner_link <code> [name...]
    Creates (or updates) a partner/influencer code and returns the deep link.
    """
    if not _is_admin(update):
        update.message.reply_text("You are not allowed to use this command.")
        return

    if not context.args:
        update.message.reply_text("Usage: /partner_link <CODE> [Partner Name]")
        return

    code = context.args[0].strip().upper()
    name = " ".join(context.args[1:]).strip() or code

    partner, created = create_partner(code, name, created_by=update.effective_user.id)
    bot_username = context.bot.username or "YourBot"
    deep_link = f"https://t.me/{bot_username}?start=ref_{partner['code']}"

    status_line = "✅ Created partner link." if created else "ℹ️ Partner link already exists. Details refreshed."
    update.message.reply_text(
        f"{status_line}\n"
        f"Name: {partner['name']}\n"
        f"Code: {partner['code']}\n"
        f"Kind: {partner.get('kind', 'influencer')}\n"
        f"Link: {deep_link}"
    )


def admin_partner_stats(update: Update, context: CallbackContext):
    """
    /partner_stats <code>
    Shows referral and paying-user counts for a partner code.
    """
    if not _is_admin(update):
        update.message.reply_text("You are not allowed to use this command.")
        return

    if not context.args:
        update.message.reply_text("Usage: /partner_stats <CODE>")
        return

    code = context.args[0].strip().upper()
    partner = get_partner(code) or {"code": code, "name": code, "kind": "influencer"}
    stats = compute_partner_stats(code)

    bot_username = context.bot.username or "YourBot"
    deep_link = f"https://t.me/{bot_username}?start=ref_{code}"

    update.message.reply_text(
        f"📣 Partner: {partner.get('name', code)}\n"
        f"Code: {partner.get('code', code)}\n"
        f"Kind: {partner.get('kind', 'influencer')}\n"
        f"Referrals: {stats['total_referrals']}\n"
        f"Paying referrals: {stats['paying_referrals']}\n"
        f"Link: {deep_link}"
    )
