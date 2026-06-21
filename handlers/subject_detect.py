from telegram import Update
from telegram.ext import CallbackContext
from ai.domain_classifier import classify_subject
from config import CREDIT_COST

def detect_subject(update: Update, context: CallbackContext):
    raw_text = context.user_data.get("smm_raw_text")

    subject_auto, tags = classify_subject(raw_text)

    context.user_data["smm_subject"] = subject_auto
    context.user_data["smm_tags"] = tags

    # Estimate credits: simple rule
    word_count = len(raw_text.split())
    if word_count < 200:
        cost = CREDIT_COST["short_passage"]
    elif word_count < 500:
        cost = CREDIT_COST["medium_passage"]
    else:
        cost = CREDIT_COST["long_passage"]

    context.user_data["smm_cost"] = cost

    msg = (
        f"Detected subject: {subject_auto}\n"
        f"Words: {word_count}\n"
        f"Estimated cost: {cost} credits\n\n"
        "Confirm?"
    )

    kb = [
        [{"text": "✅ Confirm", "callback_data": "smm_confirm"}],
        [{"text": "✏️ Change Subject", "callback_data": "smm_change_subject"}],
        [{"text": "⬅️ Cancel", "callback_data": "back_main"}],
    ]

    update.message.reply_text(msg)
    return 1002
